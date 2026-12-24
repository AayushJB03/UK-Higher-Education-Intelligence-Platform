"""Local provenance, run journals and explicitly authorised snapshots."""

import os
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime
from json import dumps
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import TextIO
from uuid import uuid4

from filelock import FileLock
from pydantic import BaseModel, ValidationError

from university_intelligence.ingestion.fetch import IngestionError
from university_intelligence.ingestion.parse import PARSER_VERSION, ParsedPage
from university_intelligence.ingestion.registry import Source

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class SourceState(BaseModel):
    id: str
    fetch_url: str
    citation_url: str
    title: str
    raw_sha256: str
    content_sha256: str
    parser_version: str
    retrieved_at: datetime
    checked_at: datetime
    etag: str | None = None
    last_modified: str | None = None

    def validators(self) -> dict[str, str]:
        if self.etag:
            return {"If-None-Match": self.etag}
        if self.last_modified:
            return {"If-Modified-Since": self.last_modified}
        return {}


def default_state_dir() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    else:
        base = Path(
            os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state"
        )
    return base / "ukhe-intelligence"


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        except BaseException:
            file.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


class Store:
    def __init__(self, root: Path) -> None:
        self.root = root.expanduser().resolve()
        if self.root.is_relative_to(PROJECT_ROOT):
            raise IngestionError(
                "inside_checkout", "Use a state directory outside the checkout"
            )

    def path(self, *parts: str) -> Path:
        path = self.root.joinpath(*parts)
        if not path.resolve().is_relative_to(self.root):
            raise IngestionError(
                "outside_state", "Storage path escapes the state directory"
            )
        return path

    @contextmanager
    def run(self) -> Iterator[TextIO]:
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if os.name != "nt" and self.root.stat().st_mode & 0o077:
            raise IngestionError(
                "public_state", "State directory must be private to its owner"
            )
        with FileLock(str(self.path(".lock")), timeout=0):
            journal = self.path("runs", f"{uuid4().hex}.jsonl")
            journal.parent.mkdir(mode=0o700, exist_ok=True)
            with journal.open("x", encoding="utf-8") as file:
                yield file

    def latest(self, source: Source) -> SourceState | None:
        try:
            state = SourceState.model_validate_json(
                self.path("sources", f"{source.id}.json").read_bytes()
            )
        except FileNotFoundError:
            return None
        except ValidationError as exc:
            raise IngestionError(
                "invalid_state", "Stored source metadata is invalid"
            ) from exc
        if state.id != source.id:
            raise IngestionError("invalid_state", "Stored source ID does not match")
        if (
            state.fetch_url != source.fetch_url
            or state.parser_version != PARSER_VERSION
        ):
            return None
        return state

    def save_latest(self, state: SourceState) -> None:
        path = self.path("sources", f"{state.id}.json")
        atomic_write(path, state.model_dump_json(indent=2).encode("utf-8"))

    def save_replay(
        self, source: Source, body: bytes, page: ParsedPage
    ) -> tuple[str, str]:
        raw = self.path("blobs", f"{page.raw_sha256}.html")
        parsed = self.path(
            "replays", source.id, f"{PARSER_VERSION}-{page.raw_sha256}.json"
        )
        if not raw.exists():
            atomic_write(raw, body)
        if not parsed.exists():
            record = {
                "source": source.model_dump(),
                "parser_version": PARSER_VERSION,
                "document": asdict(page),
            }
            atomic_write(
                parsed, dumps(record, ensure_ascii=False, indent=2).encode("utf-8")
            )
        return raw.relative_to(self.root).as_posix(), parsed.relative_to(
            self.root
        ).as_posix()
