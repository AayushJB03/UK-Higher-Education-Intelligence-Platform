from datetime import UTC, datetime

import pytest
from sqlalchemy import Engine, inspect

from university_intelligence.persistence.facts import Evidence
from university_intelligence.retrieval.corpus import Corpus, Passage, Provenance
from university_intelligence.retrieval.search import index_corpus, search


def test_postgres_fts_reuses_corpus_and_ranks_with_provenance(
    migrated_database: Engine,
) -> None:
    evidence = Evidence(locator="main [row 1]", excerpt_sha256="a" * 64)
    provenance = Provenance(
        source_id="L01",
        title="Fixture",
        citation_url="https://courses.leeds.ac.uk/fixture",
        fetch_url="https://courses.leeds.ac.uk/fixture",
        observed_at=datetime(2026, 1, 1, tzinfo=UTC),
        raw_sha256="b" * 64,
        content_sha256="c" * 64,
        parser_version="fixture",
        extractor_version="fixture",
        evidence=(evidence,),
    )
    corpus = Corpus(
        passages=(
            Passage(
                id="a",
                university="leeds",
                entry_year=2027,
                heading="Leeds tuition fees",
                body="Annual costs GBP 1000.",
                provenance=provenance,
            ),
            Passage(
                id="b",
                university="leeds",
                entry_year=2027,
                heading="Leeds tuition fees",
                body="Annual costs GBP 1000.",
                provenance=provenance,
            ),
            Passage(
                id="c",
                university="york",
                entry_year=2028,
                heading="York scholarship",
                body="Example tuition rebate.",
                provenance=provenance,
            ),
        )
    )
    engine = migrated_database
    assert index_corpus(engine, corpus)
    assert not index_corpus(engine, corpus)
    assert Corpus.model_validate_json(corpus.model_dump_json()).id == corpus.id
    indexes = inspect(engine).get_indexes("lexical_passage")
    assert any(
        index["dialect_options"].get("postgresql_using") == "gin" for index in indexes
    )
    with engine.connect() as connection:
        results = search(connection, corpus.id, "What are tuition fees?")
        assert [hit["passage_id"] for hit in results] == ["a", "b", "c"]
        assert results[0]["provenance"] == provenance.model_dump(mode="json")
        assert [
            hit["passage_id"]
            for hit in search(
                connection,
                corpus.id,
                "tuition",
                university="york",
                entry_year=2028,
            )
        ] == ["c"]
        assert search(connection, corpus.id, "the and") == []
        assert search(connection, corpus.id, "query's < punctuation & ?") == []
        with pytest.raises(ValueError):
            search(connection, corpus.id, "x" * 501)
