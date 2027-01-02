from pathlib import Path

import pytest

from university_intelligence.qa.evaluate import (
    RankingArtifact,
    aggregate,
    evaluate,
    passage_slot,
    score_answer,
)
from university_intelligence.qa.grounded import AnswerRequest, answer
from university_intelligence.retrieval.corpus import Corpus
from university_intelligence.retrieval.evaluate import Dataset

HERE = Path(__file__).parents[1] / "benchmarks"


@pytest.fixture
def corpus() -> Corpus:
    return Corpus.model_validate_json((HERE / "phase4/corpus.json").read_bytes())


@pytest.fixture
def dataset() -> Dataset:
    return Dataset.model_validate_json((HERE / "phase4/development.json").read_bytes())


def test_canonical_claim_and_citation_scored(corpus: Corpus, dataset: Dataset) -> None:
    question = dataset.questions[0]
    passage = next(p for p in corpus.passages if p.id in question.relevant)
    result = answer(corpus, AnswerRequest(slots=(passage_slot(passage),)))
    score = score_answer(corpus, question, result)
    assert (
        score.required
        == score.correct
        == score.citation_links
        == score.valid_links
        == 1
    )
    assert score.faithful == 1 and score.unsupported == score.withheld == 0


def test_wrong_claim_and_citation_are_not_counted(
    corpus: Corpus, dataset: Dataset
) -> None:
    question = dataset.questions[0]
    passage = next(p for p in corpus.passages if p.id in question.relevant)
    baseline = answer(corpus, AnswerRequest(slots=(passage_slot(passage),)))
    unit = baseline.results[0]
    assert unit.claim is not None
    fabricated = unit.claim.model_copy(
        update={"text": "GBP 999", "evidence_ids": ("fake",)}
    )
    corrupted = baseline.model_copy(
        update={"results": (unit.model_copy(update={"claim": fabricated}),)}
    )
    score = score_answer(corpus, question, corrupted)
    assert score.correct == score.faithful == score.valid_links == 0
    assert score.claims == score.unsupported == score.citation_links == 1
    assert score.withheld == 0


def test_missing_provenance_invalidates_citation(
    corpus: Corpus, dataset: Dataset
) -> None:
    question = dataset.questions[0]
    passage = next(p for p in corpus.passages if p.id in question.relevant)
    result = answer(corpus, AnswerRequest(slots=(passage_slot(passage),)))
    score = score_answer(corpus, question, result.model_copy(update={"evidence": ()}))
    assert score.valid_links == score.faithful == score.correct == 0
    assert score.unsupported == 0  # The fact itself is canonical, but uncited.


def test_irrelevant_canonical_fact_not_correct(
    corpus: Corpus, dataset: Dataset
) -> None:
    question = dataset.questions[0]
    irrelevant = next(p for p in corpus.passages if p.id not in question.relevant)
    result = answer(corpus, AnswerRequest(slots=(passage_slot(irrelevant),)))
    score = score_answer(corpus, question, result)
    assert score.faithful == 1 and score.correct == score.relevant_claims == 0
    assert score.withheld == 1


def test_empty_output_reports_undefined_precision(
    corpus: Corpus, dataset: Dataset
) -> None:
    score = score_answer(corpus, dataset.questions[0], None)
    summary = aggregate([score])
    assert summary["citation_precision"] == {
        "numerator": 0,
        "denominator": 0,
        "value": None,
    }
    assert score.withheld == 1


def test_gold_scope_diagnostic(corpus: Corpus, dataset: Dataset) -> None:
    result = evaluate(corpus, dataset, mode="gold_scope")
    assert result["resolution_counts"] == {"gold_scope": 26}
    assert result["overall"] is not None


def test_rank_hash_and_ids_checked(corpus: Corpus, dataset: Dataset) -> None:
    path = HERE / "phase6/scope/dense-both-run.json"
    ranking = RankingArtifact.model_validate_json(path.read_bytes())
    ranking.verify(corpus, dataset)
    with pytest.raises(ValueError, match="hash mismatch"):
        ranking.model_copy(update={"corpus_id": "bad"}).verify(corpus, dataset)
    wrong = dict(ranking.ranked_ids)
    wrong["D01"] = ("invented-id",)
    with pytest.raises(ValueError, match="invalid ranking"):
        ranking.model_copy(update={"ranked_ids": wrong}).verify(corpus, dataset)


def test_natural_replay_filters_claims_without_supplying_gold_scope(
    corpus: Corpus, dataset: Dataset
) -> None:
    ranking = RankingArtifact.model_validate_json(
        (HERE / "phase6/fts-run.json").read_bytes()
    )
    ranked = {**ranking.ranked_ids, "D02": ()}
    result = evaluate(
        corpus,
        dataset,
        mode="natural",
        depth=3,
        ranking=ranking.model_copy(update={"ranked_ids": ranked}),
    )
    rows = result["rows"]
    assert isinstance(rows, list)
    assert rows[0]["id"] == "D01" and rows[0]["resolution"] == "unsupported"
    assert rows[1]["id"] == "D02" and rows[1]["resolution"] == "resolved"
    assert rows[1]["output"]["answer"]["results"][0]["reason"] == "not_retrieved"
    assert rows[1]["score"]["claims"] == 0


def test_refuses_held_out_split_without_reading_it(
    corpus: Corpus, dataset: Dataset
) -> None:
    with pytest.raises(ValueError, match="development split"):
        evaluate(
            corpus, dataset.model_copy(update={"split": "held_out"}), mode="natural"
        )
