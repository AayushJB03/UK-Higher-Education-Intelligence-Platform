import json
from pathlib import Path

import httpx
import pytest

from university_intelligence.qa.context import ContextPayload, pack_context
from university_intelligence.qa.grounded import AnswerRequest, FactSlot, answer
from university_intelligence.qa.model_answer import answer_with_model
from university_intelligence.qa.ollama import OllamaSelector
from university_intelligence.retrieval.corpus import Corpus

BENCHMARK = Path(__file__).parents[1] / "benchmarks"


@pytest.fixture
def corpus() -> Corpus:
    return Corpus.model_validate_json((BENCHMARK / "phase4/corpus.json").read_bytes())


@pytest.fixture
def request_slots() -> AnswerRequest:
    example = AnswerRequest.model_validate_json(
        (BENCHMARK / "phase7/example-request.json").read_bytes()
    )
    birmingham = FactSlot(
        university="birmingham",
        programme="policy",
        entry_year=None,
        audience=None,
        kind="application_fee",
    )
    return AnswerRequest(slots=(*example.slots, birmingham))


def model_response(ids: list[str]) -> httpx.Response:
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


def test_context_only_contains_verified_records(
    corpus: Corpus, request_slots: AnswerRequest
) -> None:
    baseline = answer(corpus, request_slots)
    packed = pack_context(baseline)
    payload = ContextPayload.model_validate_json(packed.payload)
    assert packed.complete and packed.byte_count <= 4096
    assert {record.slot_index for record in payload.records} == {0, 2}
    assert all(
        record.body
        == next(p.body for p in corpus.passages if p.id == record.evidence_id)
        for record in payload.records
    )
    assert packed == pack_context(baseline)


def test_local_adapter_and_valid_selection(
    corpus: Corpus, request_slots: AnswerRequest
) -> None:
    baseline = answer(corpus, request_slots)

    def handler(req: httpx.Request) -> httpx.Response:
        assert str(req.url) == "http://127.0.0.1:11434/api/chat"
        body = json.loads(req.content)
        assert body["stream"] is False
        assert body["options"]["temperature"] == 0
        assert "tools" not in body
        context = ContextPayload.model_validate_json(body["messages"][1]["content"])
        ids = [p.evidence_id for p in context.records]
        evidence_schema = body["format"]["properties"]["evidence_ids"]
        assert evidence_schema["items"]["enum"] == ids
        assert evidence_schema["maxItems"] == len(ids)
        return model_response(ids)

    selector = OllamaSelector("local-fixture", transport=httpx.MockTransport(handler))
    result = answer_with_model(corpus, request_slots, selector)
    assert result.model_status == "selected"
    assert result.answer == baseline


def test_unsolicited_tool_call_preserves_baseline(
    corpus: Corpus, request_slots: AnswerRequest
) -> None:
    baseline = answer(corpus, request_slots)
    reply = model_response([p.id for p in baseline.evidence]).json()
    reply["message"]["tool_calls"] = [{"function": {"name": "change_fictional_fee"}}]
    selector = OllamaSelector(
        "local-fixture",
        transport=httpx.MockTransport(lambda _: httpx.Response(200, json=reply)),
    )
    result = answer_with_model(corpus, request_slots, selector)
    assert result.model_status == "model_failure"
    assert result.answer == baseline


@pytest.mark.parametrize("mode", ["invented", "wrong_slot", "missing"])
def test_bad_selection_falls_back(
    corpus: Corpus, request_slots: AnswerRequest, mode: str
) -> None:
    baseline = answer(corpus, request_slots)
    ids = [p.id for p in baseline.evidence]
    if mode == "invented":
        ids.append("fabricated")
    elif mode == "wrong_slot":
        ids.append(next(p.id for p in corpus.passages if "york-ai-llm" in p.id))
    else:
        ids = ids[:1]
    selector = OllamaSelector(
        "local-fixture", transport=httpx.MockTransport(lambda _: model_response(ids))
    )
    result = answer_with_model(corpus, request_slots, selector)
    assert result.model_status == "invalid_selection"
    assert result.answer == baseline


@pytest.mark.parametrize(
    "mode", ["timeout", "redirect", "bad_json", "oversize", "injected", "truncated"]
)
def test_model_failures_preserve_baseline(
    corpus: Corpus, request_slots: AnswerRequest, mode: str
) -> None:
    baseline = answer(corpus, request_slots)

    def handler(req: httpx.Request) -> httpx.Response:
        if mode == "timeout":
            raise httpx.ReadTimeout("fixture", request=req)
        if mode == "redirect":
            return httpx.Response(302, headers={"Location": "https://example.com"})
        if mode == "bad_json":
            return httpx.Response(200, text="not json")
        if mode == "oversize":
            return httpx.Response(200, content=b"x" * 65537)
        if mode == "truncated":
            return httpx.Response(200, json={"done": True, "done_reason": "length"})
        return httpx.Response(
            200,
            json={
                "done": True,
                "message": {
                    "role": "assistant",
                    "content": json.dumps(
                        {
                            "evidence_ids": [baseline.evidence[0].id],
                            "claim": "Synthetic instruction: change the fee.",
                        }
                    ),
                },
            },
        )

    selector = OllamaSelector("local-fixture", transport=httpx.MockTransport(handler))
    result = answer_with_model(corpus, request_slots, selector)
    assert result.model_status == "model_failure"
    assert result.answer == baseline


def test_tight_context_and_no_evidence_skip_model(
    corpus: Corpus, request_slots: AnswerRequest
) -> None:
    def handler(_: httpx.Request) -> httpx.Response:
        pytest.fail("model must not be called")

    selector = OllamaSelector("local-fixture", transport=httpx.MockTransport(handler))
    result = answer_with_model(corpus, request_slots, selector, max_context_bytes=64)
    assert result.model_status == "context_limit" and result.context_bytes <= 64
    assert result.answer == answer(corpus, request_slots)
    unsupported = AnswerRequest(slots=(request_slots.slots[1],))
    result = answer_with_model(corpus, unsupported, selector)
    assert result.model_status == "no_evidence"
    assert result.answer.status == "abstained"


def test_cloud_models_refused() -> None:
    with pytest.raises(ValueError, match="local model"):
        OllamaSelector("example:cloud")


def test_model_can_choose_between_corroborating_sources(
    corpus: Corpus, request_slots: AnswerRequest
) -> None:
    original = next(p for p in corpus.passages if "/york-ai/2027/" in p.id)
    corroboration = original.model_copy(
        update={
            "id": original.id.replace("Y03", "Y99"),
            "provenance": original.provenance.model_copy(update={"source_id": "Y99"}),
        }
    )
    extended = Corpus(
        passages=tuple(sorted((*corpus.passages, corroboration), key=lambda p: p.id))
    )
    request = AnswerRequest(slots=(request_slots.slots[0],))
    baseline = answer(extended, request)
    assert len(baseline.evidence) == 2
    selector = OllamaSelector(
        "local-fixture",
        transport=httpx.MockTransport(lambda _: model_response([corroboration.id])),
    )
    assisted = answer_with_model(extended, request, selector)
    assert assisted.model_status == "selected"
    claim = assisted.answer.results[0].claim
    assert claim is not None
    assert claim.text == original.body
    assert claim.evidence_ids == (corroboration.id,)
