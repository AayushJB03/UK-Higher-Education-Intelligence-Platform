"""Resolve a question and invoke only the grounded answer path."""

from university_intelligence.qa.context import DEFAULT_CONTEXT_BYTES
from university_intelligence.qa.grounded import GroundedAnswer, answer
from university_intelligence.qa.model_answer import (
    ModelAnswer,
    Selector,
    answer_with_model,
)
from university_intelligence.qa.questions import Resolution, resolve
from university_intelligence.retrieval.corpus import Corpus, Model


class QuestionAnswer(Model):
    resolution: Resolution
    answer: GroundedAnswer | ModelAnswer | None = None


def answer_question(
    corpus: Corpus,
    question: str,
    *,
    selector: Selector | None = None,
    candidate_ids: tuple[str, ...] | None = None,
    max_context_bytes: int = DEFAULT_CONTEXT_BYTES,
) -> QuestionAnswer:
    resolution = resolve(question, corpus=corpus)
    if resolution.request is None:
        return QuestionAnswer(resolution=resolution)
    if selector is None:
        result = answer(corpus, resolution.request, candidate_ids=candidate_ids)
        return QuestionAnswer(resolution=resolution, answer=result)
    assisted = answer_with_model(
        corpus,
        resolution.request,
        selector,
        candidate_ids=candidate_ids,
        max_context_bytes=max_context_bytes,
    )
    return QuestionAnswer(resolution=resolution, answer=assisted)
