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

## Increment 7.3 - Natural-language question resolution

Reproduce with `uv run --locked python -m benchmarks.phase7.question_smoke`.
The [saved JSON](question-smoke.json) contains five synthetic examples,
the resolved scope or clarification issues, and the grounded answer where
applicable. These are functional examples, not development/held-out scores.

| Request | Resolution | Answer |
| --- | --- | --- |
| York AI tuition, international including EU, 2027 | resolved | answered |
| Same York request for 2028 | resolved | abstained: wrong_year |
| York AI tuition, Indian students, 2027 | clarification | none: applicant category |
| Leeds MSc AI tuition, 2027 | clarification | none: exact programme |
| Birmingham application fee, unspecified and undated | resolved | answered |

Thirty new question tests passed, exercising canonical programme titles,
audience and year boundaries, unsupported/malicious suffixes, the model
and ranked-candidate gates, and clarification before model invocation.
The local regression suite excluding the known crashing native ONNX encoder
test module returned 95 passed, 12 skipped. Full repository Ruff and mypy
checks passed, including the new smoke runner. No held-out questions were
scored; no live LLM inference was verified.

## Increment 7.4 - Development QA evaluation (1 January 2027)

Reproduce the development-only evaluation from the repository root:

```powershell
uv run --locked python -m benchmarks.phase7.evaluate_qa
```

[Raw run and per-question outputs](development-qa-run.json).
The runner validates the corpus hash, development dataset hash, ranking
artifact question IDs and evidence IDs before replay. The run records the
source and ranking file hashes, configuration, per-question results and
category/university slices. It does not read the held-out dataset.

### End-to-end natural-language baseline

The existing narrow grammar returned **unsupported for all 30 original
development questions**. It answered **0/33 supported units** across the 26
answerable/partially answerable questions and completed 0/26 supported
question sets. Strict accuracy on the 24 fully answerable questions was 0/24.
No claims were emitted for any of the four wholly unanswerable questions,
but this is not a measured correct-reason abstention rate. Citation precision,
coverage, faithfulness and unsupported-claim rate are undefined because
there were no emitted claims. This result reveals a parser coverage problem,
not poor retrieval.

### Gold-scope answer-gate diagnostic

For the 26 questions with judged evidence, derive exact requested slots from
their gold passage IDs. Feed those known slots to the answer gate, either
with the full frozen corpus or with saved candidate IDs at depths 3 and 5.
This deliberately uses labels and cannot be described as end-to-end QA.
It excludes unresolved units (two partially answerable questions and four
wholly unanswerable questions) rather than pretending to resolve them.

| Ranker (replayed candidates) | Correct supported units @3 | @5 | Complete supported question sets @3 | @5 |
| --- | ---: | ---: | ---: | ---: |
| Full corpus with gold slots | 33/33 | 33/33 | 26/26 | 26/26 |
| Unfiltered FTS | 32/33 | 32/33 | 25/26 | 25/26 |
| Unfiltered dense | 30/33 | 33/33 | 24/26 | 26/26 |
| Unfiltered RRF | 32/33 | 32/33 | 25/26 | 25/26 |
| Scoped FTS | 32/33 | 33/33 | 25/26 | 26/26 |
| Scoped dense | 33/33 | 33/33 | 26/26 | 26/26 |
| Scoped RRF | 33/33 | 33/33 | 26/26 | 26/26 |
| Scoped FTS + MiniLM | 33/33 | 33/33 | 26/26 | 26/26 |
| Scoped dense + MiniLM | 33/33 | 33/33 | 26/26 | 26/26 |

All emitted claim-to-citation links were valid in these diagnostic arms.
Exact canonical faithfulness and citation coverage were 100% of emitted
claims (30-33 per arm), with zero unsupported or irrelevant claims.
Missing units were withheld, not guessed. Strict fully answerable item
accuracy ranged from 22/24 (unfiltered dense at 3) to 24/24 (complete
evidence). D17 and D24 accounted for the three missing units in dense
at depth 3. These are exact canonical-text and scope checks, not a
general semantic entailment or free-form hallucination benchmark.

### Explicit abstention stress tests

Five separately defined synthetic structured requests produced the expected
reason and no claim: wrong year, audience mismatch, missing fact, missing
ranked candidate, and contradictory evidence (synthetic second source).
Correct-reason abstention was **5/5** in this small stress set.
This is separate from original natural-language test accuracy.

### Verification and next work

Eight new evaluator tests passed. Regression verification: **103 passed,
12 skipped**, excluding the known crashing native ONNX encoder module.
Ruff and strict mypy passed, including the benchmark runner.
No live LLM, retrieval runtime or held-out score was measured.
The next priority is to improve natural-language scope resolution and
measure the development improvement against this frozen baseline without
weakening ambiguity or unsupported-fact safeguards.

## Increment 7.5 - Expanded question coverage

The resolver accepts additional scoped tuition and deadline forms, a general
postgraduate taught application fee question, and comparisons of tuition
across named programmes or between home and international rates. It returns
separate evidence-backed results for the requested slots. A general application
fee question can match undated policy evidence, which carries no guarantee of
current applicability.

| Metric on the original development questions | Increment 7.4 | Increment 7.5 |
| --- | ---: | ---: |
| Supported units answered correctly | 0/33 | 11/33 |
| Complete supported question sets | 0/26 | 9/26 |
| Strict accuracy on fully answerable questions | 0/24 | 9/24 |
| Valid claim-to-citation links | Undefined | 11/11 |
| Unsupported claims | 0 emitted claims | 0/11 |
| Wholly unanswerable questions with no emitted claims | 4/4 | 4/4 |

The same 30 development questions informed the parser changes and measured
their effect. These results measure development coverage. The 15 held-out
questions remain unscored. The remaining 21 questions were unsupported by the
grammar. They include unsupported qualification and scholarship requests,
questions with missing scope, date ranges or intake months, and more complex
comparisons. The four wholly unanswerable questions produced no claims, but
the run did not score correct-reason abstention.

Reproduce the [natural-language run](development-qa-expanded-run.json) against
the frozen corpus, without replaying rankings or changing the earlier artifact.

```sh
uv run --locked python -m benchmarks.phase7.evaluate_qa --natural-output benchmarks/phase7/development-qa-expanded-run.json
```

Verification on Linux reported 121 tests passed and 13 skipped. The run
included native ONNX module collection. PostgreSQL and real-model integration
checks require their respective runtime dependencies.

## Increment 7.6 - Published IELTS requirements

The resolver accepts questions about overall and component scores and
comparisons of named programmes. For questions without an explicit year it
uses a single published scope per programme from applicant-unspecified IELTS
evidence in the frozen snapshot. Multiple year scopes prompt clarification,
even if retrieval returns evidence from only one year. Dated and undated
records retain their own scope. The answer gate still checks conflicting
evidence and retrieval candidate IDs. For a compound question about scores
and a degree taught in English, the response cites the scores and flags the
waiver clause as unresolved.

| Metric on the original development questions | Increment 7.5 | Increment 7.6 |
| --- | ---: | ---: |
| Supported units answered correctly | 11/33 | 18/33 |
| Complete supported question sets | 9/26 | 15/26 |
| Strict accuracy on fully answerable questions | 9/24 | 14/24 |
| Valid claim-to-citation links | 11/11 | 18/18 |
| Unsupported claims | 0/11 | 0/18 |
| Wholly unanswerable questions with no emitted claims | 4/4 | 4/4 |

The seven additional supported units came from D04, D05, D06, D13, D14 and
D18. D06 remains partially answerable because its waiver clause is unresolved.
The same development questions informed the implementation. The held-out set
remains unscored. Reproduce the [IELTS development run](development-qa-ielts-run.json)
using the original frozen corpus.

```sh
uv run --locked python -m benchmarks.phase7.evaluate_qa --natural-output benchmarks/phase7/development-qa-ielts-run.json
```

Local verification reported 133 tests passed and 13 skipped. The skipped
tests require PostgreSQL or pinned local model files.
