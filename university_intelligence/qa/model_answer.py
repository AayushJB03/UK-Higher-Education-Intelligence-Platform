"""Optional model selection with deterministic fallback and citation checks."""

from typing import Literal, Protocol

from university_intelligence.qa.context import (
    DEFAULT_CONTEXT_BYTES,
    PackedContext,
    pack_context,
)
from university_intelligence.qa.grounded import AnswerRequest, GroundedAnswer, answer
from university_intelligence.qa.ollama import EvidenceSelection, ModelFailure
from university_intelligence.retrieval.corpus import Corpus, Model


class Selector(Protocol):
    def select(self, context: PackedContext) -> EvidenceSelection: ...


class ModelAnswer(Model):
    model_status: Literal[
        "selected", "no_evidence", "context_limit", "model_failure", "invalid_selection"
    ]
    context_bytes: int
    answer: GroundedAnswer


def answer_with_model(
    corpus: Corpus,
    request: AnswerRequest,
    selector: Selector,
    *,
    candidate_ids: tuple[str, ...] | None = None,
    max_context_bytes: int = DEFAULT_CONTEXT_BYTES,
) -> ModelAnswer:
    baseline = answer(corpus, request, candidate_ids=candidate_ids)
    context = pack_context(baseline, max_bytes=max_context_bytes)
    size = context.byte_count
    if not context.required_groups:
        return ModelAnswer(
            model_status="no_evidence", context_bytes=size, answer=baseline
        )
    if not context.complete:
        return ModelAnswer(
            model_status="context_limit", context_bytes=size, answer=baseline
        )
    try:
        selection = selector.select(context)
    except ModelFailure:
        return ModelAnswer(
            model_status="model_failure", context_bytes=size, answer=baseline
        )
    chosen = set(selection.evidence_ids)
    if not chosen <= set(context.evidence_ids) or not all(
        chosen & required for required in context.required_groups
    ):
        return ModelAnswer(
            model_status="invalid_selection", context_bytes=size, answer=baseline
        )
    verified = answer(corpus, request, candidate_ids=selection.evidence_ids)
    return ModelAnswer(model_status="selected", context_bytes=size, answer=verified)
