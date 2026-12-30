"""Reproduce the Phase 7 structured and controlled-model smoke results."""

import json
from pathlib import Path

import httpx

from university_intelligence.qa.context import ContextPayload
from university_intelligence.qa.grounded import AnswerRequest, answer
from university_intelligence.qa.model_answer import answer_with_model
from university_intelligence.qa.ollama import OllamaSelector
from university_intelligence.retrieval.corpus import Corpus

HERE = Path(__file__).resolve().parent


def main() -> None:
    corpus = Corpus.model_validate_json(
        (HERE.parent / "phase4" / "corpus.json").read_bytes()
    )
    request = AnswerRequest.model_validate_json(
        (HERE / "example-request.json").read_bytes()
    )
    baseline = answer(corpus, request)

    def select(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        context = ContextPayload.model_validate_json(body["messages"][1]["content"])
        ids = [item.evidence_id for item in context.records]
        return httpx.Response(
            200,
            json={
                "done": True,
                "done_reason": "stop",
                "message": {
                    "role": "assistant",
                    "content": json.dumps({"evidence_ids": ids}),
                },
            },
        )

    def unavailable(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("controlled fixture", request=request)

    selected = answer_with_model(
        corpus,
        request,
        OllamaSelector("local-fixture", transport=httpx.MockTransport(select)),
    )
    fallback = answer_with_model(
        corpus,
        request,
        OllamaSelector("local-fixture", transport=httpx.MockTransport(unavailable)),
    )
    assert selected.model_status == "selected"
    assert fallback.model_status == "model_failure"
    assert selected.answer == fallback.answer == baseline
    for filename, result in (
        ("structured-smoke.json", baseline),
        ("controlled-model-smoke.json", selected),
        ("controlled-fallback-smoke.json", fallback),
    ):
        (HERE / filename).write_text(
            result.model_dump_json(indent=2, ensure_ascii=True) + "\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
