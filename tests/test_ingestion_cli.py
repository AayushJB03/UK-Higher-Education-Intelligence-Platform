import json
from io import StringIO
from pathlib import Path

import httpx
import pytest

from university_intelligence.ingestion import cli
from university_intelligence.ingestion.fetch import Fetcher
from university_intelligence.ingestion.registry import load_registry
from university_intelligence.ingestion.store import PROJECT_ROOT, Store

HTML = (
    b"<title>Synthetic page</title><main id='main'><h2>Example</h2><p>Body</p></main>"
)


def test_replay_is_private_and_idempotent(tmp_path: Path) -> None:
    state = tmp_path / "store"
    fixture = tmp_path / "fixture.html"
    fixture.write_bytes(HTML)
    for source in ["L01", "B01", "Y01", "Y01"]:
        assert (
            cli.main(["--state-dir", str(state), "replay", source, str(fixture)]) == 0
        )

    assert len(list((state / "blobs").glob("*.html"))) == 1
    assert len(list((state / "replays").glob("*/*.json"))) == 3
    assert len(list((state / "runs").glob("*.jsonl"))) == 4
    assert not (state / "sources").exists()


def test_state_inside_checkout_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        cli.main(["--state-dir", str(PROJECT_ROOT), "replay", "Y01", str(tmp_path)])
        == 1
    )
    assert "outside the checkout" in capsys.readouterr().err


def test_conditional_revalidation_and_parse_failure_preserve_metadata(
    tmp_path: Path,
) -> None:
    source = load_registry()["Y01"]
    store = Store(tmp_path / "state")
    requests: list[str | None] = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/robots.txt":
            return httpx.Response(404)
        requests.append(request.headers.get("if-none-match"))
        if len(requests) == 2 or len(requests) == 4:
            return httpx.Response(304)
        return httpx.Response(
            200,
            content=HTML if len(requests) == 1 else b"<title>Wrong template</title>",
            headers={
                "Content-Type": "text/html",
                "ETag": '"first"' if len(requests) == 1 else '"unexpected"',
            },
        )

    log = StringIO()
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        # Isolate this test from network and wall-clock delay.
        fetcher = Fetcher(client, check_host=lambda _: None, sleep=lambda _: None)
        assert cli.fetch_sources([source], store, fetcher, log) == 0
        initial = store.latest(source)
        assert initial is not None
        assert cli.fetch_sources([source], store, fetcher, log) == 0
        revalidated = store.latest(source)
        assert revalidated is not None
        assert revalidated.retrieved_at == initial.retrieved_at
        assert revalidated.checked_at >= initial.checked_at
        assert cli.fetch_sources([source], store, fetcher, log) == 1
        assert store.latest(source) == revalidated
        assert cli.fetch_sources([source], store, fetcher, log) == 0

    assert requests == [None, '"first"', '"first"', '"first"']
    events = [json.loads(line) for line in log.getvalue().splitlines()]
    assert [item["outcome"] for item in events] == [
        "fetched",
        "not_modified",
        "failed",
        "not_modified",
    ]
    assert events[2]["error"] == "template_mismatch"
    assert not (store.root / "blobs").exists()
    assert not (store.root / "replays").exists()
