"""Idempotent, timestamp-ordered publication of extracted source observations."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from sqlalchemy import Connection, Engine, insert, select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from university_intelligence.ingestion.fetch import IngestionError
from university_intelligence.ingestion.parse import PARSER_VERSION, ParsedPage
from university_intelligence.ingestion.registry import Source
from university_intelligence.persistence import schema as db
from university_intelligence.persistence.extract import EXTRACTOR_VERSION
from university_intelligence.persistence.facts import Evidence, Fact

Mode = Literal["live", "replay"]


@dataclass(frozen=True)
class ImportResult:
    outcome: Literal["published", "unchanged", "reobserved", "historical"]
    version_id: int
    batch_id: int
    facts: int


def store_facts(connection: Connection, batch_id: int, facts: Sequence[Fact]) -> None:
    references: dict[Evidence, int] = {}
    for fact in facts:
        fact_id = connection.execute(
            insert(db.fact)
            .values(
                batch_id=batch_id,
                fact_key=fact.key,
                kind=fact.value.kind,
                programme_key=fact.programme_key,
                entry_year=fact.entry_year,
                audience=fact.audience,
                value=fact.value.model_dump(mode="json"),
                verification_status="extracted",
            )
            .returning(db.fact.c.id)
        ).scalar_one()
        for item in dict.fromkeys(fact.evidence):
            if item not in references:
                references[item] = connection.execute(
                    insert(db.evidence)
                    .values(batch_id=batch_id, **item.model_dump())
                    .returning(db.evidence.c.id)
                ).scalar_one()
            connection.execute(
                insert(db.fact_evidence).values(
                    batch_id=batch_id,
                    fact_id=fact_id,
                    evidence_id=references[item],
                )
            )


def persist(
    engine: Engine,
    source: Source,
    page: ParsedPage,
    facts: Sequence[Fact],
    *,
    mode: Mode,
    observed_at: datetime,
) -> ImportResult:
    if observed_at.tzinfo is None or observed_at.utcoffset() is None:
        raise IngestionError(
            "missing_timezone", "Observation timestamp needs an offset"
        )
    if not facts or len({item.key for item in facts}) != len(facts):
        raise IngestionError(
            "invalid_fact_set", "Fact set is empty or contains overlapping scope"
        )

    with engine.begin() as connection:
        connection.execute(
            pg_insert(db.source)
            .values(
                id=source.id,
                university=source.university,
            )
            .on_conflict_do_nothing(index_elements=[db.source.c.id])
        )
        # Serialise writers for one source while leaving different sources independent.
        connection.execute(
            select(db.source.c.id).where(db.source.c.id == source.id).with_for_update()
        ).scalar_one()
        version_id = ensure_version(connection, source, page)
        batch_id = ensure_batch(connection, source, page, facts, version_id, mode)

        connection.execute(
            pg_insert(db.observation)
            .values(
                batch_id=batch_id,
                observed_at=observed_at,
            )
            .on_conflict_do_nothing()
        )
        previous = connection.execute(
            select(db.publication.c.batch_id, db.publication.c.observed_at).where(
                db.publication.c.source_id == source.id,
                db.publication.c.mode == mode,
            )
        ).one_or_none()
        if previous is not None and observed_at <= previous.observed_at:
            if observed_at < previous.observed_at:
                return ImportResult("historical", version_id, batch_id, len(facts))
            if batch_id != previous.batch_id:
                raise IngestionError(
                    "conflicting_observation",
                    "Distinct batches share an observation time",
                )
            return ImportResult("unchanged", version_id, batch_id, len(facts))

        candidate = pg_insert(db.publication).values(
            source_id=source.id,
            mode=mode,
            batch_id=batch_id,
            observed_at=observed_at,
        )
        connection.execute(
            candidate.on_conflict_do_update(
                index_elements=[db.publication.c.source_id, db.publication.c.mode],
                set_={
                    "batch_id": candidate.excluded.batch_id,
                    "observed_at": candidate.excluded.observed_at,
                },
            )
        )
        outcome: Literal["published", "reobserved"] = (
            "reobserved"
            if previous is not None and previous.batch_id == batch_id
            else "published"
        )
        return ImportResult(outcome, version_id, batch_id, len(facts))


def ensure_version(connection: Connection, source: Source, page: ParsedPage) -> int:
    version_id = connection.execute(
        select(db.version.c.id).where(
            db.version.c.source_id == source.id,
            db.version.c.fetch_url == source.fetch_url,
            db.version.c.raw_sha256 == page.raw_sha256,
        )
    ).scalar_one_or_none()
    if version_id is None:
        version_id = connection.execute(
            insert(db.version)
            .values(
                source_id=source.id,
                fetch_url=source.fetch_url,
                citation_url=source.citation_url,
                title=page.title[:300],
                raw_sha256=page.raw_sha256,
            )
            .returning(db.version.c.id)
        ).scalar_one()
    return int(version_id)


def ensure_batch(
    connection: Connection,
    source: Source,
    page: ParsedPage,
    facts: Sequence[Fact],
    version_id: int,
    mode: Mode,
) -> int:
    existing = connection.execute(
        select(db.batch.c.id, db.batch.c.content_sha256).where(
            db.batch.c.version_id == version_id,
            db.batch.c.mode == mode,
            db.batch.c.parser_version == PARSER_VERSION,
            db.batch.c.extractor_version == EXTRACTOR_VERSION,
        )
    ).one_or_none()
    if existing is not None:
        if existing.content_sha256 != page.content_sha256:
            raise IngestionError(
                "parser_version_conflict", "Same parser version gave different output"
            )
        return int(existing.id)
    batch_id = connection.execute(
        insert(db.batch)
        .values(
            source_id=source.id,
            version_id=version_id,
            mode=mode,
            parser_version=PARSER_VERSION,
            extractor_version=EXTRACTOR_VERSION,
            content_sha256=page.content_sha256,
        )
        .returning(db.batch.c.id)
    ).scalar_one()
    store_facts(connection, batch_id, facts)
    return int(batch_id)


def current_facts(
    engine: Engine, *, mode: Mode = "live", source_id: str | None = None
) -> list[dict[str, object]]:
    joined = (
        db.publication.join(db.batch, db.publication.c.batch_id == db.batch.c.id)
        .join(db.version, db.batch.c.version_id == db.version.c.id)
        .join(db.source, db.publication.c.source_id == db.source.c.id)
        .join(db.fact, db.fact.c.batch_id == db.batch.c.id)
        .join(db.fact_evidence, db.fact.c.id == db.fact_evidence.c.fact_id)
        .join(db.evidence, db.fact_evidence.c.evidence_id == db.evidence.c.id)
    )
    query = (
        select(
            db.fact.c.id.label("fact_id"),
            db.source.c.university,
            db.publication.c.source_id,
            db.publication.c.mode,
            db.publication.c.observed_at,
            db.version.c.id.label("source_version_id"),
            db.version.c.title,
            db.version.c.fetch_url,
            db.version.c.citation_url,
            db.version.c.raw_sha256,
            db.batch.c.content_sha256,
            db.batch.c.parser_version,
            db.batch.c.extractor_version,
            db.fact.c.kind,
            db.fact.c.programme_key,
            db.fact.c.entry_year,
            db.fact.c.audience,
            db.fact.c.value,
            db.fact.c.verification_status,
            db.evidence.c.locator,
            db.evidence.c.excerpt_sha256,
        )
        .select_from(joined)
        .where(db.publication.c.mode == mode)
        .order_by(db.publication.c.source_id, db.fact.c.id, db.evidence.c.id)
    )
    if source_id is not None:
        query = query.where(db.publication.c.source_id == source_id)
    grouped: dict[int, dict[str, object]] = {}
    references: dict[int, list[dict[str, str]]] = {}
    with engine.connect() as connection:
        for row in connection.execute(query).mappings():
            record = dict(row)
            locator = record.pop("locator")
            fingerprint = record.pop("excerpt_sha256")
            identifier = record["fact_id"]
            if identifier not in grouped:
                references[identifier] = []
                grouped[identifier] = {**record, "evidence": references[identifier]}
            references[identifier].append(
                {"locator": locator, "excerpt_sha256": fingerprint}
            )
    return list(grouped.values())
