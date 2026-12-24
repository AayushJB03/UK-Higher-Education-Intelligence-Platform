from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from json import loads
from pathlib import Path
from threading import Barrier

import pytest
from sqlalchemy import Engine, func, select
from sqlalchemy.exc import IntegrityError

from university_intelligence.ingestion.registry import load_registry
from university_intelligence.persistence import cli
from university_intelligence.persistence import schema as db
from university_intelligence.persistence.repository import current_facts

AS_OF = datetime(2026, 12, 24, 10, tzinfo=UTC)
PAGE = b"""
<main id="main"><h1>International (including EU) tuition fee rates 2027/28 entry</h1>
<p>You'll need to pay an annual tuition fee for your postgraduate taught course.</p>
<p>Artificial Intelligence (MSc)</p><ul><li>Full-time (1 year): &pound;25,100</li></ul>
<p>Artificial Intelligence with Large Language Models (MSc)</p>
<ul><li>Full-time (1 year): &pound;24,400</li></ul>
</main>
"""


def test_duplicate_observation_and_older_replacement(migrated_database: Engine) -> None:
    source = load_registry()["Y03"]
    engine = migrated_database
    before = cli.import_page(engine, source, PAGE, mode="live", observed_at=AS_OF)
    duplicate = cli.import_page(engine, source, PAGE, mode="live", observed_at=AS_OF)
    with engine.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(db.observation)) == 1
        assert connection.scalar(select(func.count()).select_from(db.fact)) == 2
    assert before["batch_id"] == duplicate["batch_id"]
    assert duplicate["outcome"] == "unchanged"

    changed = PAGE.replace(b"25,100", b"25,200")
    latest = AS_OF + timedelta(days=1)
    assert (
        cli.import_page(
            engine,
            source,
            changed,
            mode="live",
            observed_at=latest,
        )["outcome"]
        == "published"
    )
    assert (
        cli.import_page(
            engine,
            source,
            PAGE,
            mode="live",
            observed_at=AS_OF - timedelta(days=1),
        )["outcome"]
        == "historical"
    )
    facts = current_facts(engine, source_id="Y03")
    assert len(facts) == 2
    course = next(item for item in facts if item["programme_key"] == "york-ai")
    assert course["observed_at"] == latest
    assert course["value"] == {
        "kind": "tuition_fee",
        "currency": "GBP",
        "basis": "annual",
        "amount_minor": 2_520_000,
        "study_mode": "full_time",
        "explicit_waiver": False,
    }
    assert "evidence" in course and isinstance(course["evidence"], list)
    assert len(course["evidence"]) == 4
    with engine.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(db.version)) == 2


def test_mid_import_database_failure_rolls_back_candidate(
    migrated_database: Engine,
) -> None:
    source = load_registry()["Y03"]
    engine = migrated_database
    cli.import_page(engine, source, PAGE, mode="live", observed_at=AS_OF)
    original = current_facts(engine)
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "ALTER TABLE fact_observation ADD CONSTRAINT test_reject_amount "
            "CHECK ((value->>'amount_minor')::integer <> 2560000)"
        )

    # The first candidate fact can be inserted; the second violates the database check.
    candidate = PAGE.replace(b"24,400", b"25,600")
    with pytest.raises(IntegrityError):
        cli.import_page(
            engine,
            source,
            candidate,
            mode="live",
            observed_at=AS_OF + timedelta(days=1),
        )
    assert current_facts(engine) == original
    with engine.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(db.version)) == 1
        assert connection.scalar(select(func.count()).select_from(db.fact)) == 2


def test_concurrent_imports_leave_latest_observation_current(
    migrated_database: Engine,
) -> None:
    source = load_registry()["Y03"]
    engine = migrated_database
    start = Barrier(2)

    def import_at(day: int) -> None:
        start.wait(timeout=5)
        cli.import_page(
            engine, source, PAGE, mode="live", observed_at=AS_OF + timedelta(days=day)
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(import_at, [1, 2]))
    assert {row["observed_at"] for row in current_facts(engine)} == {
        AS_OF + timedelta(days=2)
    }
    with engine.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(db.batch)) == 1
        assert connection.scalar(select(func.count()).select_from(db.observation)) == 2


def test_replay_and_show_use_a_separate_publication(
    migrated_database: Engine,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    fixture = tmp_path / "test.html"
    fixture.write_bytes(PAGE)
    monkeypatch.setattr(cli, "make_engine", lambda _: migrated_database)
    assert (
        cli.main(["replay", "Y03", str(fixture), "--observed-at", AS_OF.isoformat()])
        == 0
    )
    assert loads(capsys.readouterr().out)["facts"] == 2
    assert cli.main(["show", "--source", "Y03"]) == 0
    assert not capsys.readouterr().out
    assert cli.main(["show", "--mode", "replay", "--source", "Y03"]) == 0
    replayed = [loads(line) for line in capsys.readouterr().out.splitlines()]
    assert len(replayed) == 2
    assert all(fact["mode"] == "replay" and fact["evidence"] for fact in replayed)
