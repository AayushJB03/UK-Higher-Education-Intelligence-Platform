from collections.abc import Sequence
from pathlib import Path

import pytest
from sqlalchemy import Engine, func, select

from university_intelligence.persistence.schema import (
    EMBEDDING_DIMENSIONS,
    dense_collection,
)
from university_intelligence.retrieval.corpus import Corpus
from university_intelligence.retrieval.dense import (
    index_dense,
    search_vector,
    validate_vector,
)
from university_intelligence.retrieval.hybrid import search_hybrid
from university_intelligence.retrieval.scope import PassageScope
from university_intelligence.retrieval.search import search

CORPUS = Path(__file__).parents[1] / "benchmarks/phase4/corpus.json"


def axis(index: int) -> list[float]:
    return [float(position == index) for position in range(EMBEDDING_DIMENSIONS)]


class FixtureEncoder:
    id = "fixture-v1"
    calls = 0

    def passages(self, values: Sequence[str]) -> Sequence[Sequence[float]]:
        self.calls += 1
        return [axis(i) for i, _ in enumerate(values)]

    def query(self, value: str) -> Sequence[float]:
        return axis(0)


def test_exact_vectors_keep_identity_scope_and_provenance(
    migrated_database: Engine,
) -> None:
    corpus = Corpus.model_validate_json(CORPUS.read_bytes())
    encoder = FixtureEncoder()
    assert index_dense(migrated_database, corpus, encoder).created
    assert not index_dense(migrated_database, corpus, encoder).created
    assert encoder.calls == 1
    with migrated_database.connect() as connection:
        rows = search_vector(connection, corpus.id, encoder.id, axis(0), limit=3)
        assert [row["passage_id"] for row in rows] == [
            p.id for p in corpus.passages[:3]
        ]
        assert rows[0]["score"] == 1
        assert rows[1]["score"] == 0
        assert rows[0]["provenance"] == corpus.passages[0].provenance.model_dump(
            mode="json"
        )
        scoped = search_vector(
            connection,
            corpus.id,
            encoder.id,
            axis(0),
            university="york",
            entry_year=2027,
        )
        assert scoped and all(row["university"] == "york" for row in scoped)
        assert search_vector(connection, corpus.id, "unknown", axis(0)) == []


class InvalidEncoder(FixtureEncoder):
    def passages(self, values: Sequence[str]) -> Sequence[Sequence[float]]:
        return [axis(0) for _ in values[:-1]]


def test_programme_and_audience_filters_apply_before_each_limit(
    migrated_database: Engine,
) -> None:
    corpus = Corpus.model_validate_json(CORPUS.read_bytes())
    encoder = FixtureEncoder()
    index_dense(migrated_database, corpus, encoder)
    scope = PassageScope(
        programmes=("york/york-ai", "york/policy"),
        audiences=("international_incl_eu",),
    )
    wrong_scope = PassageScope(programmes=("leeds/york-ai",))
    expected = "Y03/york-ai/2027/international_incl_eu/tuition_fee"
    query = "York AI tuition international deadline"
    with migrated_database.connect() as connection:
        lexical = search(connection, corpus.id, query, scope=scope, limit=1)
        dense = search_vector(
            connection, corpus.id, encoder.id, axis(0), scope=scope, limit=1
        )
        hybrid = search_hybrid(
            connection,
            corpus.id,
            encoder.id,
            query,
            axis(0),
            scope=scope,
            candidate_depth=1,
            limit=1,
        )
        for hits in (lexical, dense, hybrid):
            assert [hit["passage_id"] for hit in hits] == [expected]
        assert search(connection, corpus.id, query, scope=wrong_scope) == []
        assert search(connection, corpus.id, query, scope=scope, entry_year=2028) == []


def test_incomplete_embedding_set_is_not_published(migrated_database: Engine) -> None:
    corpus = Corpus.model_validate_json(CORPUS.read_bytes())
    with pytest.raises(ValueError, match="embedding count"):
        index_dense(migrated_database, corpus, InvalidEncoder())
    with migrated_database.connect() as connection:
        assert (
            connection.scalar(select(func.count()).select_from(dense_collection)) == 0
        )


@pytest.mark.parametrize("vector", [[1.0], [0.0] * 384, [float("nan")] * 384])
def test_invalid_vectors_are_rejected(vector: list[float]) -> None:
    with pytest.raises(ValueError, match="finite"):
        validate_vector(vector)
