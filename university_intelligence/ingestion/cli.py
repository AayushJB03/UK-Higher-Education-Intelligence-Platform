"""CLI entry points for official metadata collection and authorised local replay."""

import argparse
import sys
from collections.abc import Sequence
from dataclasses import asdict
from datetime import UTC, datetime
from email.message import Message
from json import dumps
from pathlib import Path
from typing import TextIO

import httpx
from filelock import Timeout

from university_intelligence.ingestion.fetch import (
    MAX_HTML_BYTES,
    Attempt,
    Fetcher,
    IngestionError,
)
from university_intelligence.ingestion.parse import PARSER_VERSION, parse_html
from university_intelligence.ingestion.registry import USER_AGENT, Source, load_registry
from university_intelligence.ingestion.store import (
    SourceState,
    Store,
    default_state_dir,
)


def emit(record: dict[str, object], journal: TextIO | None = None) -> None:
    line = dumps(record)
    if journal is not None:
        journal.write(line + "\n")
        journal.flush()
    print(line)


def timestamp() -> datetime:
    return datetime.now(UTC)


def refresh(
    source: Source, store: Store, fetcher: Fetcher, attempts: list[Attempt]
) -> tuple[str, SourceState]:
    previous = store.latest(source)
    response = fetcher.fetch(
        source, previous.validators() if previous else {}, attempts
    )
    checked_at = timestamp()
    if response.status == 304 and previous is not None:
        current = previous.model_copy(
            update={
                "checked_at": checked_at,
                "citation_url": source.citation_url,
                "etag": response.headers.get("etag", previous.etag),
                "last_modified": response.headers.get(
                    "last-modified", previous.last_modified
                ),
            }
        )
        store.save_latest(current)
        return "not_modified", current

    mime = Message()
    mime["content-type"] = response.headers["content-type"]
    page = parse_html(source, response.body, encoding=mime.get_content_charset())
    current = SourceState(
        id=source.id,
        fetch_url=source.fetch_url,
        citation_url=source.citation_url,
        title=page.title[:300],
        raw_sha256=page.raw_sha256,
        content_sha256=page.content_sha256,
        parser_version=PARSER_VERSION,
        retrieved_at=checked_at,
        checked_at=checked_at,
        etag=response.headers.get("etag"),
        last_modified=response.headers.get("last-modified"),
    )
    store.save_latest(current)
    if previous is None:
        return "fetched", current
    if previous.raw_sha256 == current.raw_sha256:
        return "unchanged", current
    if previous.content_sha256 == current.content_sha256:
        return "markup_changed", current
    return "content_changed", current


def fetch_sources(
    sources: Sequence[Source], store: Store, fetcher: Fetcher, journal: TextIO
) -> int:
    failures = 0
    for source in sources:
        attempts: list[Attempt] = []
        record: dict[str, object] = {
            "event": "fetch",
            "source": source.id,
            "url": source.fetch_url,
            "started_at": timestamp().isoformat(),
        }
        try:
            outcome, latest = refresh(source, store, fetcher, attempts)
            record["outcome"] = outcome
            record["raw_sha256"] = latest.raw_sha256
            record["content_sha256"] = latest.content_sha256
        except IngestionError as exc:
            failures += 1
            record.update(outcome="failed", error=exc.code, message=str(exc))
        record["attempts"] = [asdict(attempt) for attempt in attempts]
        record["finished_at"] = timestamp().isoformat()
        emit(record, journal)
    return int(failures > 0)


def replay(source: Source, path: Path, store: Store, journal: TextIO) -> int:
    record: dict[str, object] = {
        "event": "replay",
        "source": source.id,
        "started_at": timestamp().isoformat(),
    }
    code = 0
    try:
        with path.open("rb") as file:
            body = file.read(MAX_HTML_BYTES + 1)
        if len(body) > MAX_HTML_BYTES:
            raise IngestionError(
                "response_too_large", "Replay input exceeds byte limit"
            )
        page = parse_html(source, body)
        raw, parsed = store.save_replay(source, body, page)
        record.update(outcome="replayed", raw=raw, parsed=parsed)
    except IngestionError as exc:
        code = 1
        record.update(outcome="failed", error=exc.code, message=str(exc))
    except OSError:
        code = 1
        record.update(
            outcome="failed", error="local_io", message="Replay file I/O failed"
        )
    record["finished_at"] = timestamp().isoformat()
    emit(record, journal)
    return code


def main(argv: Sequence[str] | None = None) -> int:
    registry = load_registry()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state-dir", type=Path, default=default_state_dir())
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="list the approved source representations")
    live = commands.add_parser(
        "fetch", help="fetch and keep metadata and fingerprints only"
    )
    scope = live.add_mutually_exclusive_group()
    scope.add_argument("--source", action="append", choices=sorted(registry))
    scope.add_argument("--university", choices=("leeds", "birmingham", "york"))
    offline = commands.add_parser(
        "replay", help="retain an authorised local HTML input privately"
    )
    offline.add_argument("source_id", choices=sorted(registry))
    offline.add_argument(
        "input", type=Path, help="local HTML you have permission to retain"
    )
    args = parser.parse_args(argv)

    if args.command == "list":
        for source in registry.values():
            emit(
                {
                    "source": source.id,
                    "university": source.university,
                    "kind": source.kind,
                    "url": source.fetch_url,
                }
            )
        return 0

    try:
        store = Store(args.state_dir)
        with store.run() as journal:
            if args.command == "replay":
                return replay(registry[args.source_id], args.input, store, journal)

            selected = [
                source
                for source in registry.values()
                if (not args.source or source.id in args.source)
                and (not args.university or source.university == args.university)
            ]
            with httpx.Client(
                headers={"User-Agent": USER_AGENT},
                timeout=httpx.Timeout(10, connect=5),
                follow_redirects=False,
            ) as client:
                return fetch_sources(selected, store, Fetcher(client), journal)
    except IngestionError as exc:
        print(f"{exc.code}: {exc}", file=sys.stderr)
    except Timeout:
        print("Another ingest process is using the state directory.", file=sys.stderr)
    except OSError:
        print("Could not read or write the local ingestion state.", file=sys.stderr)
    return 1
