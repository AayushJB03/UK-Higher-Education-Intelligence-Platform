"""Publish source-backed facts to PostgreSQL or inspect current observations."""

import argparse
import sys
from collections.abc import Sequence
from dataclasses import asdict
from datetime import UTC, datetime
from email.message import Message
from pathlib import Path

import httpx
from pydantic import ValidationError
from sqlalchemy import Engine
from sqlalchemy.exc import SQLAlchemyError

from university_intelligence.config import Settings
from university_intelligence.ingestion.cli import emit
from university_intelligence.ingestion.fetch import (
    MAX_HTML_BYTES,
    Attempt,
    Fetcher,
    IngestionError,
)
from university_intelligence.ingestion.parse import parse_html
from university_intelligence.ingestion.registry import USER_AGENT, Source, load_registry
from university_intelligence.persistence.db import make_engine
from university_intelligence.persistence.extract import EXTRACTABLE, extract
from university_intelligence.persistence.repository import Mode, current_facts, persist


def observation_time(value: str) -> datetime:
    try:
        result = datetime.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            "Use an ISO 8601 timestamp with a timezone"
        ) from exc
    if result.tzinfo is None or result.utcoffset() is None:
        raise argparse.ArgumentTypeError("Use an ISO 8601 timestamp with a timezone")
    return result


def import_page(
    engine: Engine,
    source: Source,
    body: bytes,
    *,
    mode: Mode,
    observed_at: datetime,
    encoding: str | None = None,
) -> dict[str, object]:
    page = parse_html(source, body, encoding=encoding)
    facts = extract(source, page, body)
    result = persist(engine, source, page, facts, mode=mode, observed_at=observed_at)
    return {"source": source.id, "mode": mode, **asdict(result)}


def live_import(engine: Engine, sources: Sequence[Source]) -> int:
    failed = False
    with httpx.Client(
        headers={"User-Agent": USER_AGENT},
        follow_redirects=False,
        timeout=httpx.Timeout(10, connect=5),
    ) as client:
        fetcher = Fetcher(client)
        for source in sources:
            attempts: list[Attempt] = []
            try:
                fetched = fetcher.fetch(source, {}, attempts)
                fetched_at = datetime.now(UTC)
                mime = Message()
                mime["content-type"] = fetched.headers["content-type"]
                result = import_page(
                    engine,
                    source,
                    fetched.body,
                    mode="live",
                    observed_at=fetched_at,
                    encoding=mime.get_content_charset(),
                )
                emit({**result, "attempts": [asdict(attempt) for attempt in attempts]})
            except (IngestionError, SQLAlchemyError, ValidationError) as exc:
                failed = True
                error = (
                    exc.code if isinstance(exc, IngestionError) else type(exc).__name__
                )
                emit(
                    {
                        "source": source.id,
                        "outcome": "failed",
                        "error": error,
                        "attempts": [asdict(attempt) for attempt in attempts],
                    }
                )
    return int(failed)


def write_output(record: dict[str, object]) -> None:
    observed_at = record.get("observed_at")
    if isinstance(observed_at, datetime):
        record = {**record, "observed_at": observed_at.isoformat()}
    emit(record)


def main(argv: Sequence[str] | None = None) -> int:
    registry = load_registry()
    supported = sorted(EXTRACTABLE)
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    fetch = sub.add_parser(
        "fetch", help="publish facts from the reviewed official HTML"
    )
    fetch.add_argument("--source", action="append", choices=supported)
    replay = sub.add_parser(
        "replay", help="import authorised local HTML into replay scope"
    )
    replay.add_argument("source", choices=supported)
    replay.add_argument("input", type=Path)
    replay.add_argument("--observed-at", required=True, type=observation_time)
    show = sub.add_parser(
        "show", help="print current facts and their evidence references"
    )
    show.add_argument("--source", choices=supported)
    show.add_argument("--mode", choices=("live", "replay"), default="live")
    args = parser.parse_args(argv)

    engine = None
    try:
        engine = make_engine(Settings())
        if args.command == "fetch":
            return live_import(
                engine,
                [registry[key] for key in dict.fromkeys(args.source or supported)],
            )
        if args.command == "show":
            for record in current_facts(engine, mode=args.mode, source_id=args.source):
                write_output(record)
            return 0
        with args.input.open("rb") as file:
            body = file.read(MAX_HTML_BYTES + 1)
        if len(body) > MAX_HTML_BYTES:
            raise IngestionError(
                "response_too_large", "Replay input exceeds byte limit"
            )
        emit(
            import_page(
                engine,
                registry[args.source],
                body,
                mode="replay",
                observed_at=args.observed_at,
            )
        )
        return 0
    except IngestionError as exc:
        print(f"{exc.code}: {exc}", file=sys.stderr)
    except (OSError, SQLAlchemyError, ValidationError) as exc:
        print(
            f"Persistence command failed ({type(exc).__name__}). "
            "Check settings and migrations.",
            file=sys.stderr,
        )
    finally:
        if engine is not None:
            engine.dispose()
    return 1
