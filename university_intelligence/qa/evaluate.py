"""Exact canonical-fact scoring and development-only QA diagnostics."""

from dataclasses import asdict, dataclass
from hashlib import sha256
from typing import Literal

from pydantic import BaseModel

from university_intelligence.qa.grounded import (
    AnswerRequest,
    FactSlot,
    GroundedAnswer,
    answer,
)
from university_intelligence.qa.question_answer import answer_question
from university_intelligence.retrieval.corpus import Corpus, Passage
from university_intelligence.retrieval.evaluate import Dataset, Question


def passage_slot(passage: Passage) -> FactSlot:
    source, programme, year, audience, kind = passage.id.split("/")
    if source != passage.provenance.source_id or year != str(
        passage.entry_year or "undated"
    ):
        raise ValueError("inconsistent passage identity")
    return FactSlot.model_validate(
        {
            "university": passage.university,
            "programme": programme,
            "entry_year": passage.entry_year,
            "audience": None if audience == "all" else audience,
            "kind": kind,
        }
    )


@dataclass(frozen=True)
class ItemScore:
    required: int
    correct: int
    withheld: int
    claims: int
    faithful: int
    unsupported: int
    relevant_claims: int
    citation_links: int
    valid_links: int


def score_answer(
    corpus: Corpus, question: Question, result: GroundedAnswer | None
) -> ItemScore:
    """Use exact stored heading/body and slot scope; never trust emitted citations."""
    trusted = {p.id: p for p in corpus.passages}
    expected = question.relevant
    expected_slots = {key: passage_slot(trusted[key]) for key in expected}
    if result is None:
        return ItemScore(len(expected), 0, len(expected), 0, 0, 0, 0, 0, 0)
    if result.corpus_id != corpus.id:
        raise ValueError("answer and corpus hashes differ")
    supplied = {p.id: p for p in result.evidence}
    correct: set[str] = set()
    attempted: set[str] = set()
    claims = faithful = unsupported = relevant_claims = links = valid_links = 0
    for unit in result.results:
        claim = unit.claim
        if claim is None:
            continue
        claims += 1
        attempted.update(
            key for key, slot in expected_slots.items() if slot == unit.slot
        )
        # A canonical fact can be true but irrelevant to the asked question.
        canonical = {
            p.id
            for p in corpus.passages
            if passage_slot(p) == unit.slot
            and p.heading == claim.heading
            and p.body == claim.text
        }
        if not canonical:
            unsupported += 1
        valid: set[str] = set()
        for key in claim.evidence_ids:
            links += 1
            if (
                key in canonical
                and key not in valid
                and supplied.get(key) == trusted[key]
                and key in unit.evidence_ids
                and unit.status == "answered"
            ):
                valid.add(key)
                valid_links += 1
        if valid:
            faithful += 1
        matched = valid & expected
        if matched:
            relevant_claims += 1
            correct.update(matched)
    return ItemScore(
        len(expected),
        len(correct),
        len(expected - attempted),
        claims,
        faithful,
        unsupported,
        relevant_claims,
        links,
        valid_links,
    )


def _ratio(numerator: int, denominator: int) -> dict[str, int | float | None]:
    return {
        "numerator": numerator,
        "denominator": denominator,
        "value": round(numerator / denominator, 6) if denominator else None,
    }


def aggregate(scores: list[ItemScore]) -> dict[str, object]:
    required = sum(s.required for s in scores)
    correct = sum(s.correct for s in scores)
    claims = sum(s.claims for s in scores)
    faithful = sum(s.faithful for s in scores)
    answerable = [s for s in scores if s.required]
    return {
        "questions": len(scores),
        "supported_unit_correctness": _ratio(correct, required),
        "complete_supported_questions": _ratio(
            sum(s.correct == s.required for s in answerable), len(answerable)
        ),
        "false_abstention_or_unresolved": _ratio(
            sum(s.withheld for s in scores), required
        ),
        "citation_precision": _ratio(
            sum(s.valid_links for s in scores), sum(s.citation_links for s in scores)
        ),
        "citation_coverage": _ratio(faithful, claims),
        "exact_canonical_faithfulness": _ratio(faithful, claims),
        "unsupported_claim_rate": _ratio(sum(s.unsupported for s in scores), claims),
        "relevant_claim_rate": _ratio(sum(s.relevant_claims for s in scores), claims),
    }


class RankingArtifact(BaseModel):
    corpus_id: str
    development_sha256: str
    ranked_ids: dict[str, tuple[str, ...]]

    def verify(self, corpus: Corpus, dataset: Dataset) -> None:
        if (
            self.corpus_id != corpus.id
            or self.development_sha256
            != sha256(dataset.model_dump_json().encode("utf-8")).hexdigest()
        ):
            raise ValueError("ranking artifact hash mismatch")
        if set(self.ranked_ids) != {q.id for q in dataset.questions}:
            raise ValueError("ranking artifact question IDs differ")
        known = {p.id for p in corpus.passages}
        for ids in self.ranked_ids.values():
            if len(set(ids)) != len(ids) or not set(ids) <= known:
                raise ValueError("invalid ranking evidence IDs")


def evaluate(
    corpus: Corpus,
    dataset: Dataset,
    *,
    mode: Literal["natural", "gold_scope"],
    ranking: RankingArtifact | None = None,
    depth: int = 5,
) -> dict[str, object]:
    """Gold-scope mode is diagnostic: it derives slots from gold evidence IDs."""
    if dataset.split != "development":
        raise ValueError("QA evaluation accepts the development split only")
    dataset.check_corpus(corpus)
    if depth not in (3, 5):
        raise ValueError("depth must be 3 or 5")
    if ranking is not None:
        ranking.verify(corpus, dataset)
        if mode != "gold_scope":
            raise ValueError("ranking replay requires explicit gold scopes")
    trusted = {p.id: p for p in corpus.passages}
    rows: list[dict[str, object]] = []
    scores: list[ItemScore] = []
    by_category: dict[str, list[ItemScore]] = {}
    by_university: dict[str, list[ItemScore]] = {}
    resolution_counts: dict[str, int] = {}
    no_claim_unanswerable = 0
    fully_answerable = strict_correct = 0
    for question in dataset.questions:
        resolved: str
        grounded: GroundedAnswer | None
        if mode == "natural":
            output = answer_question(corpus, question.query)
            resolved = output.resolution.status
            assert output.answer is None or isinstance(output.answer, GroundedAnswer)
            grounded = output.answer
            payload = output.model_dump(mode="json")
        elif question.expected:
            request = AnswerRequest(
                slots=tuple(
                    dict.fromkeys(
                        passage_slot(trusted[item.passage_id])
                        for item in question.expected
                    )
                )
            )
            candidates = ranking.ranked_ids[question.id][:depth] if ranking else None
            grounded = answer(corpus, request, candidate_ids=candidates)
            resolved = "gold_scope"
            payload = grounded.model_dump(mode="json")
        else:
            # Cannot measure explicit abstention by supplying no gold scope.
            continue
        score = score_answer(corpus, question, grounded)
        scores.append(score)
        if question.expected and not question.unresolved:
            fully_answerable += 1
            strict_correct += int(
                score.correct == score.required
                and score.claims <= score.required
                and score.claims == score.faithful == score.relevant_claims
                and score.citation_links == score.valid_links
                and score.unsupported == 0
            )
        by_category.setdefault(question.category, []).append(score)
        by_university.setdefault(question.university, []).append(score)
        resolution_counts[resolved] = resolution_counts.get(resolved, 0) + 1
        if not question.expected and score.claims == 0:
            no_claim_unanswerable += 1
        rows.append(
            {
                "id": question.id,
                "resolution": resolved,
                "score": asdict(score),
                "output": payload,
            }
        )
    return {
        "mode": mode,
        "depth": depth if ranking is not None else None,
        "resolution_counts": resolution_counts,
        "no_claim_wholly_unanswerable": no_claim_unanswerable
        if mode == "natural"
        else None,
        "strict_fully_answerable_item_accuracy": _ratio(
            strict_correct, fully_answerable
        ),
        "overall": aggregate(scores),
        "by_category": {k: aggregate(v) for k, v in sorted(by_category.items())},
        "by_university": {k: aggregate(v) for k, v in sorted(by_university.items())},
        "rows": rows,
    }
