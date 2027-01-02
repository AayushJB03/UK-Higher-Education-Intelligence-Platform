"""Resolve explicit fact requests against a trusted, frozen evidence corpus."""

from typing import Annotated, Literal

from pydantic import Field, model_validator

from university_intelligence.ingestion.registry import University
from university_intelligence.persistence.facts import Audience
from university_intelligence.retrieval.corpus import Corpus, Model, Passage

FactKind = Literal[
    "tuition_fee", "application_fee", "english_requirement", "application_deadline"
]


class FactSlot(Model):
    university: University
    programme: Annotated[str, Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")]
    entry_year: Annotated[int, Field(ge=2000, le=2100)] | None
    audience: Audience | None
    kind: FactKind

    @classmethod
    def from_passage(cls, passage: Passage) -> "FactSlot":
        _, programme, _, audience, kind = _identity(passage)
        return cls.model_validate(
            {
                "university": passage.university,
                "programme": programme,
                "entry_year": passage.entry_year,
                "audience": None if audience == "all" else audience,
                "kind": kind,
            }
        )


class AnswerRequest(Model):
    slots: Annotated[tuple[FactSlot, ...], Field(min_length=1, max_length=10)]

    @model_validator(mode="after")
    def unique_slots(self) -> "AnswerRequest":
        keys = [slot.model_dump_json() for slot in self.slots]
        if len(keys) != len(set(keys)):
            raise ValueError("duplicate fact slots")
        return self


class Claim(Model):
    heading: str
    text: str
    evidence_ids: Annotated[tuple[str, ...], Field(min_length=1)]


class SlotResult(Model):
    slot: FactSlot
    status: Literal["answered", "abstained"]
    reason: (
        Literal[
            "missing_fact",
            "wrong_year",
            "audience_mismatch",
            "conflicting_evidence",
            "not_retrieved",
        ]
        | None
    ) = None
    claim: Claim | None = None
    evidence_ids: tuple[str, ...] = ()


class GroundedAnswer(Model):
    corpus_id: str
    status: Literal["answered", "partial", "abstained"]
    results: tuple[SlotResult, ...]
    evidence: tuple[Passage, ...]


def _identity(passage: Passage) -> tuple[str, str, str, str, str]:
    parts = passage.id.split("/")
    if len(parts) != 5:
        raise ValueError("invalid structured passage identity")
    source, programme, year, audience, kind = parts
    if source != passage.provenance.source_id or year != str(
        passage.entry_year or "undated"
    ):
        raise ValueError("passage identity disagrees with provenance or year")
    return source, programme, year, audience, kind


def answer(
    corpus: Corpus,
    request: AnswerRequest,
    *,
    candidate_ids: tuple[str, ...] | None = None,
) -> GroundedAnswer:
    """Render exact stored facts, never candidate-supplied or generated prose.

    Null year/audience mean an undated/unspecified source, not a wildcard.
    The full trusted corpus is checked for conflicts even with ranked candidates.
    """
    by_id = {passage.id: passage for passage in corpus.passages}
    selected = set(by_id) if candidate_ids is None else set(candidate_ids)
    if not selected <= by_id.keys():
        raise ValueError("candidate evidence ID is not in the trusted corpus")
    identities = {key: _identity(value) for key, value in by_id.items()}
    results: list[SlotResult] = []
    cited: set[str] = set()
    for slot in request.slots:
        matching = [
            p
            for p in corpus.passages
            if p.university == slot.university
            and identities[p.id][1] == slot.programme
            and identities[p.id][4] == slot.kind
        ]
        same_year = [p for p in matching if p.entry_year == slot.entry_year]
        exact = [
            p for p in same_year if identities[p.id][3] == (slot.audience or "all")
        ]
        eligible = [p for p in exact if p.id in selected]
        reason: (
            Literal[
                "missing_fact",
                "wrong_year",
                "audience_mismatch",
                "conflicting_evidence",
                "not_retrieved",
            ]
            | None
        ) = None
        if not matching:
            reason = "missing_fact"
        elif not same_year:
            reason = "wrong_year"
        elif not exact:
            reason = "audience_mismatch"
        elif len({(p.heading, p.body) for p in exact}) > 1:
            reason = "conflicting_evidence"
        elif not eligible:
            reason = "not_retrieved"
        if reason is not None:
            ids = tuple(p.id for p in exact) if reason == "conflicting_evidence" else ()
            cited.update(ids)
            results.append(
                SlotResult(
                    slot=slot, status="abstained", reason=reason, evidence_ids=ids
                )
            )
            continue
        ids = tuple(p.id for p in eligible)
        cited.update(ids)
        results.append(
            SlotResult(
                slot=slot,
                status="answered",
                evidence_ids=ids,
                claim=Claim(
                    heading=eligible[0].heading, text=eligible[0].body, evidence_ids=ids
                ),
            )
        )
    count = sum(result.status == "answered" for result in results)
    return GroundedAnswer(
        corpus_id=corpus.id,
        status="answered"
        if count == len(results)
        else "partial"
        if count
        else "abstained",
        results=tuple(results),
        evidence=tuple(by_id[key] for key in sorted(cited)),
    )
