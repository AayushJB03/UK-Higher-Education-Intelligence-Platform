# Phase 7 - Grounded QA implementation verification

**Date:** 30 December 2026. This is a functional smoke and regression report,
not a measured live-LLM question-answering benchmark.

## Reproduce

From the repository root:

```sh
uv run --locked python -m benchmarks.phase7.smoke
uv run --locked pytest tests/test_grounded_qa.py tests/test_model_answer.py
```

The smoke runner uses the same frozen Phase 4 corpus and explicit example
request. The model branches use HTTPX MockTransport and require neither
Ollama nor internet access.

## Saved outputs

| Experiment | Outcome | Context bytes | Artifact |
| --- | --- | ---: | --- |
| Deterministic structured baseline | partial | not applicable | [JSON](structured-smoke.json) |
| Controlled model selection | selected; partial | 298 | [JSON](controlled-model-smoke.json) |
| Controlled model timeout | model_failure; partial | 298 | [JSON](controlled-fallback-smoke.json) |

All three produce the same underlying grounded answer: the frozen 2027
York AI MSc international-including-EU tuition claim is GBP 33,900 annually,
with source lineage and scope intact. The 2028 slot abstains with
`wrong_year`. The assertion checks complete answer equality, not simply
equal status. The selection and timeout responses are simulated fixtures.

A separate CLI run against the actual loopback Ollama endpoint returned
`model_failure`, preserved the partial answer, and reported 298 context
bytes. The endpoint's tags probe timed out. This is an observed availability
failure, not a successful model inference or a latency benchmark.

## Verification

| Check | Result |
| --- | --- |
| Structured QA tests | 7 passed |
| Model/context tests | 14 passed |
| Regression suite excluding native ONNX encoder test module | 65 passed, 12 skipped |
| Ruff lint / formatting, strict mypy | passed for the application and tests |
| Smoke runner lint / formatting, strict mypy | passed |

Regression command:

```sh
uv run --locked --group dense pytest -q --ignore=tests/test_dense_encoder.py
```

The native Windows ONNX import crash is a known limitation; database and
real-model integration checks were among the skipped checks. No new held-out
questions were scored. Natural-language scope resolution, exact token-budget
accounting, actual Ollama model quality, and the full QA benchmark remain open.
The evidence gate assumes the trusted corpus and does not establish live
freshness or general semantic entailment.

Previous experiments, with measured quality, latency and resource use, are
indexed in [the project results overview](../../docs/RESULTS.md).
