# Phase 6 · Cross-encoder reranking

MiniLM moved one full-text search comparison into the top three, matching
scoped dense search on all recorded aggregate quality metrics. Adding MiniLM
to dense changed three rankings and gained no measured quality. Both reranked
arms had higher warm latency and peak memory.

## Quality and latency

Quality counts use the 26 development questions with judged evidence, including
two partially answerable questions. All four wholly unanswerable questions
returned passages in every arm.

| Method | Hit@1 | Complete@3 | Complete@5 | nDCG@5 | Warm P50 / P95 | Run |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Scoped FTS | 26/26 | 25/26 | 26/26 | 0.998749 | 0.57 / 1.88 ms | [JSON](fts-run.json) |
| Scoped FTS + MiniLM | 26/26 | 26/26 | 26/26 | 1.000000 | 33.90 / 84.71 ms | [JSON](fts-minilm-run.json) |
| Scoped dense | 26/26 | 26/26 | 26/26 | 1.000000 | 21.42 / 30.76 ms | [JSON](dense-run.json) |
| Scoped dense + MiniLM | 26/26 | 26/26 | 26/26 | 1.000000 | 56.60 / 112.96 ms | [JSON](dense-minilm-run.json) |

- **D24** asks for three universities' published tuition. FTS placed the
  required York passage fourth. MiniLM moved it to third and retained the
  other two required passages in the top three. Scoped dense already had
  all three passages in the top three.
- **D17 and D18** had changes in the order of the comparison evidence.
  The rescoring preserved the complete top-three evidence sets.
- **D28** still returned York's 2027 fee for a 2028/29 request. A relevance
  score cannot establish that evidence applies to the requested year.

MiniLM changed the FTS order on 9 of 30 questions and the dense order on
3 of 30. Every reranked list contained exactly the corresponding baseline
candidates. Query and passage scoring plus ordering took 32.29 ms P50 and
83.54 ms P95 after FTS, and 32.05 ms P50 and 86.19 ms P95 after dense.
Peak process RSS was 74.6 MiB for FTS, 251.8 MiB with MiniLM after FTS,
296.2 MiB for dense and 401.0 MiB with MiniLM after dense. The reranker model
loaded in 0.42 s and 0.25 s, respectively, outside warm query latency.

## Protocol and interpretation

The experiment used code commit `042eca4742e0c04c5d99d91ccb9ec1346f804d93`,
the same 17 passages and 30 development questions, and the pre-existing
programme and audience scopes. Both unreranked arms reproduced the scoped
baseline ranks from the preceding experiment. MiniLM rescored only the
up-to-five candidates returned by each corresponding first-stage ranker.
Verification reproduced all 60 reranked lists from the saved baseline
candidates and recomputed the reported metrics. The held-out questions
remain unscored.

Each arm used a fresh process and database on the same Docker Desktop WSL2
host with Python 3.12.14, PostgreSQL 17.10, pgvector 0.8.2 and ONNX Runtime
1.32.0 for model-based arms. One warm-up pass preceded five serial repetitions
for 150 measured queries per arm. See the [reproduction guide](README.md) for
the pinned artifacts and run commands.

Scoped FTS remains the fastest measured option for complete evidence at depth
five. Scoped dense reached complete evidence at depth three with lower
measured P95 than either reranked arm. MiniLM remains an optional stage.
The small corpus, manually supplied scope and high baseline scores limit what
this experiment says about reranking on wider or noisier candidate pools.
