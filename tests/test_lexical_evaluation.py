from pathlib import Path

import pytest
from sqlalchemy import Engine

from university_intelligence.retrieval.corpus import Corpus
from university_intelligence.retrieval.evaluate import Dataset, evaluate, score

BENCHMARK = Path(__file__).parents[1] / "benchmarks" / "phase4"


def test_labels_resolve_against_corpus_and_holdout_groups_are_disjoint() -> None:
    corpus = Corpus.model_validate_json((BENCHMARK / "corpus.json").read_bytes())
    dev = Dataset.model_validate_json((BENCHMARK / "development.json").read_bytes())
    hold = Dataset.model_validate_json((BENCHMARK / "held_out.json").read_bytes())
    dev.check_corpus(corpus)
    hold.check_corpus(corpus)
    assert len(corpus.passages) == 17
    assert sum("£" in item.body for item in corpus.passages) == 8
    dev_groups = {question.group for question in dev.questions}
    held_groups = {question.group for question in hold.questions}
    assert dev_groups.isdisjoint(held_groups)
    assert (
        set()
        .union(*(item.relevant for item in dev.questions))
        .isdisjoint(set().union(*(item.relevant for item in hold.questions)))
    )
    assert (
        len({item.query.casefold() for item in (*dev.questions, *hold.questions)}) == 45
    )


def test_ranking_metrics_count_missing_passages_and_require_complete_evidence() -> None:
    result = score(["x", "a", "y", "b"], {"a", "b"})
    assert result["mrr@5"] == 0.5
    assert result["recall@1"] == 0
    assert result["recall@3"] == 0.5
    assert result["precision@3"] == pytest.approx(1 / 3)
    assert result["precision@5"] == 0.4
    assert result["complete@3"] == 0
    assert result["complete@5"] == 1
    assert 0 < result["ndcg@5"] < 1


def test_only_development_is_scored(migrated_database: Engine) -> None:
    corpus = Corpus.model_validate_json((BENCHMARK / "corpus.json").read_bytes())
    hold = Dataset.model_validate_json((BENCHMARK / "held_out.json").read_bytes())
    with pytest.raises(ValueError, match="development split"):
        evaluate(migrated_database, corpus, hold, commit="0" * 40, repeats=1)
