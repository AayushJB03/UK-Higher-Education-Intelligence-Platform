from pathlib import Path

import pytest

from university_intelligence.qa.grounded import AnswerRequest, FactSlot, answer
from university_intelligence.retrieval.corpus import Corpus

CORPUS = Path(__file__).parents[1] / "benchmarks" / "phase4" / "corpus.json"


@pytest.fixture
def corpus() -> Corpus:
    return Corpus.model_validate_json(CORPUS.read_bytes())


@pytest.fixture
def york_fee() -> FactSlot:
    return FactSlot(
        university="york",
        programme="york-ai",
        entry_year=2027,
        audience="international_incl_eu",
        kind="tuition_fee",
    )


def test_canonical_claim_and_provenance(corpus: Corpus, york_fee: FactSlot) -> None:
    result = answer(corpus, AnswerRequest(slots=(york_fee,)))
    assert result.status == "answered"
    claim = result.results[0].claim
    assert claim is not None
    source = result.evidence[0]
    assert claim.text == source.body
    assert claim.heading == source.heading
    assert claim.evidence_ids == (source.id,)
    assert source.provenance.citation_url.startswith("https://www.york.ac.uk/")
    assert result.corpus_id == corpus.id


def test_wrong_year_and_audience_abstain(corpus: Corpus, york_fee: FactSlot) -> None:
    wrong_year = york_fee.model_copy(update={"entry_year": 2028})
    home = york_fee.model_copy(update={"audience": "home"})
    missing = york_fee.model_copy(update={"kind": "english_requirement"})
    result = answer(corpus, AnswerRequest(slots=(york_fee, wrong_year, home, missing)))
    assert result.status == "partial"
    assert [item.reason for item in result.results] == [
        None,
        "wrong_year",
        "audience_mismatch",
        "missing_fact",
    ]
    assert all(item.claim is None for item in result.results[1:])
    assert len(result.evidence) == 1


def test_undated_policy_is_not_a_verified_2027_policy(corpus: Corpus) -> None:
    slot = FactSlot(
        university="birmingham",
        programme="policy",
        entry_year=None,
        audience=None,
        kind="application_fee",
    )
    verified = answer(corpus, AnswerRequest(slots=(slot,)))
    assert verified.status == "answered"
    assert verified.results[0].claim is not None
    assert "explicitly waived" in verified.results[0].claim.text
    dated = slot.model_copy(update={"entry_year": 2027})
    assert answer(corpus, AnswerRequest(slots=(dated,))).status == "abstained"


def test_candidate_gate_rejects_other_programme_and_unknown_id(
    corpus: Corpus, york_fee: FactSlot
) -> None:
    request = AnswerRequest(slots=(york_fee,))
    irrelevant = next(p.id for p in corpus.passages if "york-ai-llm" in p.id)
    result = answer(corpus, request, candidate_ids=(irrelevant,))
    assert result.results[0].reason == "not_retrieved"
    assert result.evidence == ()
    with pytest.raises(ValueError, match="trusted corpus"):
        answer(corpus, request, candidate_ids=("invented-citation",))


def test_conflict_cannot_be_hidden_by_candidate_selection(
    corpus: Corpus, york_fee: FactSlot
) -> None:
    original = next(p for p in corpus.passages if "/york-ai/2027/" in p.id)
    conflict = original.model_copy(
        update={
            "id": original.id.replace("Y03", "Y99"),
            "body": "Synthetic conflicting tuition claim.",
            "provenance": original.provenance.model_copy(update={"source_id": "Y99"}),
        }
    )
    extended = Corpus(
        passages=tuple(sorted((*corpus.passages, conflict), key=lambda p: p.id))
    )
    result = answer(
        extended, AnswerRequest(slots=(york_fee,)), candidate_ids=(original.id,)
    )
    assert result.status == "abstained"
    assert result.results[0].reason == "conflicting_evidence"
    assert result.results[0].claim is None
    assert {p.id for p in result.evidence} == {original.id, conflict.id}


def test_duplicate_slots_rejected(york_fee: FactSlot) -> None:
    with pytest.raises(ValueError, match="duplicate"):
        AnswerRequest(slots=(york_fee, york_fee))


def test_malformed_identity_fails_closed(corpus: Corpus, york_fee: FactSlot) -> None:
    bad = corpus.passages[0].model_copy(update={"entry_year": 2029})
    corrupted = Corpus(passages=(bad, *corpus.passages[1:]))
    with pytest.raises(ValueError, match="identity disagrees"):
        answer(corrupted, AnswerRequest(slots=(york_fee,)))
