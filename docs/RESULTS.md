# Research and engineering results

**Status as of 30 December 2026:** phases 0-6 complete; Phase 7 in progress.
The project uses 25 registered official sources from Leeds, Birmingham and
York, with seven fact-extraction sources and a frozen 17-passage evidence
corpus. The retrieval benchmark contains 30 development questions, including
26 with judged evidence and four wholly unanswerable questions, plus a
15-question held-out set not yet scored.

## Retrieval experiments

These results are development-only. Accuracy counts refer to the 26
questions with judged evidence (including two partially answerable questions).
They measure ranking/evidence coverage, not end-to-end answer correctness.

| Method | Hit@1 | Complete@3 | Complete@5 | Report |
| --- | ---: | ---: | ---: | --- |
| PostgreSQL full-text | 22/26 | 25/26 | 25/26 | [Phase 4](../benchmarks/phase4/REPORT.md) |
| Exact BGE dense | 24/26 | 24/26 | 26/26 | [Phase 5](../benchmarks/phase5/REPORT.md) |
| Equal-weight RRF (all tested pool depths) | 22/26 | 25/26 | 25/26 | [Phase 6, RRF](../benchmarks/phase6/REPORT.md) |
| FTS with programme and audience supplied | 26/26 | 25/26 | 26/26 | [Phase 6, scope](../benchmarks/phase6/scope/REPORT.md) |
| Dense with both scopes supplied | 26/26 | 26/26 | 26/26 | [Phase 6, scope](../benchmarks/phase6/scope/REPORT.md) |
| RRF with both scopes supplied | 26/26 | 26/26 | 26/26 | [Phase 6, scope](../benchmarks/phase6/scope/REPORT.md) |
| Scoped FTS + MiniLM reranking | 26/26 | 26/26 | 26/26 | [Phase 6, reranking](../benchmarks/phase6/rerank/REPORT.md) |

Dense retrieval raised unfiltered Hit@1 from 84.6% to 92.3%. RRF did not
improve aggregate FTS quality at any tested pool depth. Explicit scope filters
were manually supplied and improved both rankers. MiniLM improved scoped FTS
complete@3 by one question while increasing warm P95 from 1.88 ms to 84.71 ms
in the paired reranking experiment. Scoped dense already achieved 26/26 at
three, at 30.76 ms P95; dense plus MiniLM added latency without measured
quality gains. All retrieval methods returned candidate evidence for the
four wholly unanswerable questions, motivating the QA abstention gate.
The corpus is small and the labels await independent review. Do not
compare latency across different hardware/runtime configurations without
consulting the individual protocols.

## Grounded QA

[Phase 7 functional verification report and raw artifacts](../benchmarks/phase7/REPORT.md).
The deterministic baseline answers a supported 2027 fee slot, abstains for
2028, and preserves provenance. The optional local model selects evidence
rather than generating factual prose. Controlled HTTP fixtures demonstrate
valid selection and deterministic fallback; real model inference is not yet
verified because the local Ollama endpoint timed out.

65 regression tests passed with 12 skipped and the crashing native ONNX
encoder test module excluded. The earlier Phase 6 full Linux integration
suite passed 59 tests, including actual PostgreSQL and pinned model runs.
These are distinct test runs and must not be added together.

## Artifact index

All raw ranking lists, labels, corpus snapshots, experiment configuration,
and reproduction instructions remain in the linked benchmark directories:

- [Frozen benchmark and lexical baseline](../benchmarks/phase4/README.md)
- [Dense retrieval](../benchmarks/phase5/README.md)
- [Hybrid retrieval](../benchmarks/phase6/README.md)
- [Scope annotations and evaluation](../benchmarks/phase6/scope/README.md)
- [Reranker comparison](../benchmarks/phase6/rerank/README.md)
- [Grounded QA smoke outputs and instructions](../benchmarks/phase7/REPORT.md)
- [Engineering log](ENGINEERING_LOG.md)
- [Learning curriculum](LEARNING_CURRICULUM.md) and [Phase 7 note](learning/07-grounded-qa.md)

No student data, secrets, local model binaries or private documents are
included in the publishable research artifacts.

## Natural-language QA update

Increment 7.3 adds a bounded rule-based single-fact resolver. The
[question smoke experiment](../benchmarks/phase7/REPORT.md#increment-73---natural-language-question-resolution)
records two answered requests, one wrong-year abstention and two
clarifications across five synthetic examples. Thirty new resolver tests
passed. The latest local regression run was **95 passed, 12 skipped**, with
the known crashing native ONNX encoder test module excluded. The earlier
65-test result remains the historical Increment 7.2 run. This does not
establish open-ended natural-language QA accuracy or live LLM performance.

## Development QA evaluation (1 January 2027)

The [Phase 7.4 experiment](../benchmarks/phase7/REPORT.md#increment-74---development-qa-evaluation-1-january-2027)
separates raw natural-language question performance from a gold-scope
diagnostic. Original questions: **0/33 supported units answered**, all
30 questions unsupported by the current narrow grammar. With gold scopes
and full evidence: **33/33 supported units** and 26/26 complete supported
question sets. With gold scopes and saved scoped dense candidates at depth
3: the same 33/33 units, 33/33 valid citation links. Five explicit synthetic
abstention cases passed. These diagnostic scores are not natural-language
QA accuracy. The held-out dataset was not evaluated. Latest regression:
103 passed, 12 skipped with the native ONNX module excluded.

## Expanded natural-language QA

With the broader grammar, the same development questions yielded **11/33
correct supported units**, **9/26 complete supported question sets**, and
**11/11 valid citation links**. All four wholly unanswerable questions emitted
zero claims. The held-out set remains unscored. See the
[Phase 7.5 benchmark](../benchmarks/phase7/REPORT.md#increment-75---expanded-question-coverage).

## Published IELTS requirements

The IELTS resolver raised development coverage to **18/33 correct supported
units** and **15/26 complete supported question sets**, with **18/18 valid
citation links**. The results include five newly complete fully answerable
questions and the supported scores for one compound question. See the
[Phase 7.6 benchmark](../benchmarks/phase7/REPORT.md#increment-76---published-ielts-requirements).
