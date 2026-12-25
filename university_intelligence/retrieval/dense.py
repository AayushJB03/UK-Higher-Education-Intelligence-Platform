"""Store and search an exact collection of passage embeddings."""

from collections.abc import Sequence
from dataclasses import dataclass
from math import isfinite
from time import perf_counter
from typing import Protocol

from sqlalchemy import Connection, Engine, insert, select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert

from university_intelligence.persistence.schema import (
    EMBEDDING_DIMENSIONS,
    dense_collection,
    dense_embedding,
    lexical_passage,
)
from university_intelligence.retrieval.corpus import Corpus
from university_intelligence.retrieval.scope import PassageScope
from university_intelligence.retrieval.search import (
    MAX_QUERY_LENGTH,
    MAX_RESULTS,
    index_corpus,
)


class Encoder(Protocol):
    @property
    def id(self) -> str: ...

    def passages(self, values: Sequence[str]) -> Sequence[Sequence[float]]: ...

    def query(self, value: str) -> Sequence[float]: ...


@dataclass(frozen=True)
class Build:
    created: bool
    encode_ms: float
    write_ms: float


def validate_vector(vector: Sequence[float]) -> None:
    if (
        len(vector) != EMBEDDING_DIMENSIONS
        or not all(isfinite(value) for value in vector)
        or not any(vector)
    ):
        raise ValueError("expected a finite, nonzero 384-dimensional embedding")


def has_collection(connection: Connection, corpus_id: str, encoder_id: str) -> bool:
    return (
        connection.scalar(
            select(dense_collection.c.corpus_id).where(
                dense_collection.c.corpus_id == corpus_id,
                dense_collection.c.encoder_id == encoder_id,
            )
        )
        is not None
    )


def index_dense(engine: Engine, corpus: Corpus, encoder: Encoder) -> Build:
    identifier = corpus.id
    index_corpus(engine, corpus)
    with engine.connect() as connection:
        if has_collection(connection, identifier, encoder.id):
            return Build(False, 0, 0)
    start = perf_counter()
    vectors = encoder.passages(
        [f"{row.heading}\n{row.body}" for row in corpus.passages]
    )
    if len(vectors) != len(corpus.passages):
        raise ValueError("embedding count does not match the frozen corpus")
    for vector in vectors:
        validate_vector(vector)
    encode_ms = (perf_counter() - start) * 1000

    start = perf_counter()
    with engine.begin() as connection:
        row = connection.execute(
            pg_insert(dense_collection)
            .values(
                corpus_id=identifier,
                encoder_id=encoder.id,
            )
            .on_conflict_do_nothing()
            .returning(dense_collection.c.corpus_id)
        ).scalar_one_or_none()
        if row is None:
            return Build(False, encode_ms, 0)
        connection.execute(
            insert(dense_embedding),
            [
                {
                    "corpus_id": identifier,
                    "encoder_id": encoder.id,
                    "passage_id": passage.id,
                    "embedding": list(vector),
                }
                for passage, vector in zip(corpus.passages, vectors, strict=True)
            ],
        )
    return Build(True, encode_ms, (perf_counter() - start) * 1000)


def search_vector(
    connection: Connection,
    corpus_id: str,
    encoder_id: str,
    vector: Sequence[float],
    *,
    limit: int = 5,
    university: str | None = None,
    entry_year: int | None = None,
    scope: PassageScope | None = None,
) -> list[dict[str, object]]:
    validate_vector(vector)
    if not 1 <= limit <= MAX_RESULTS:
        raise ValueError(f"limit must be between 1 and {MAX_RESULTS}")

    passage_table = lexical_passage.alias("p")
    passage = passage_table.c
    embedded = dense_embedding.c
    distance = embedded.embedding.cosine_distance(list(vector))
    statement = (
        select(
            passage.passage_id,
            passage.university,
            passage.entry_year,
            passage.heading,
            passage.body,
            passage.provenance,
            (1 - distance).label("score"),
        )
        .select_from(
            dense_embedding.join(
                passage_table,
                (embedded.corpus_id == passage.corpus_id)
                & (embedded.passage_id == passage.passage_id),
            )
        )
        .where(embedded.corpus_id == corpus_id, embedded.encoder_id == encoder_id)
        .order_by(distance, passage.passage_id.collate("C"))
        .limit(limit)
    )
    if university is not None:
        statement = statement.where(passage.university == university)
    if entry_year is not None:
        statement = statement.where(passage.entry_year == entry_year)
    if scope is not None:
        predicate, binds = scope.predicate()
        if predicate:
            statement = statement.where(text(predicate).bindparams(**binds))
    return [dict(row) for row in connection.execute(statement).mappings()]


def embed_query(encoder: Encoder, query: str) -> Sequence[float] | None:
    if len(query) > MAX_QUERY_LENGTH:
        raise ValueError(f"query must have at most {MAX_QUERY_LENGTH} characters")
    return encoder.query(query) if query.strip() else None
