# Phase 6 · Reciprocal rank fusion

Equal-weight RRF changed the ranking on 24 to 26 of 30 development questions
relative to full-text search. All three candidate depths matched full-text search
on every aggregate quality metric. Dense search still provided the most complete
top-five evidence and more first-rank hits.

The comparison used code commit `0186c6aad85bb67b51906479954f1420532781a8`, the
unchanged 17-passage corpus and 30 development questions. The FTS and dense
reruns reproduced every corresponding Phase 5 passage ID and rank. The
15 held-out questions remain unscored.

[FTS run](fts-run.json) · [Dense run](dense-run.json) · [RRF 5](rrf-5-run.json) ·
[RRF 10](rrf-10-run.json) · [RRF 17](rrf-17-run.json) · [Reproduction](README.md)

## Quality and latency

Ranking metrics cover the 26 questions with judged evidence, including two
partially answerable questions. Each of the five methods returned passages for
all four wholly unanswerable questions.

| Method | Hit@1 | Recall@3 | Recall@5 | Complete@3 | Complete@5 | MRR@5 | nDCG@5 | Warm P50 / P95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Full-text search | 22/26 | 98.7% | 98.7% | 25/26 | 25/26 | 0.923 | 0.934 | 1.65 / 2.37 ms |
| Exact BGE cosine | 24/26 | 95.5% | 100% | 24/26 | 26/26 | 0.962 | 0.958 | 16.90 / 25.94 ms |
| RRF · 5 per method | 22/26 | 98.7% | 98.7% | 25/26 | 25/26 | 0.923 | 0.934 | 17.60 / 29.57 ms |
| RRF · 10 per method | 22/26 | 98.7% | 98.7% | 25/26 | 25/26 | 0.923 | 0.934 | 17.47 / 28.11 ms |
| RRF · 17 per method | 22/26 | 98.7% | 98.7% | 25/26 | 25/26 | 0.923 | 0.934 | 17.10 / 28.49 ms |

All three RRF configurations had the same paired complete-evidence outcomes.

- **D05 and D08** recovered complete evidence at rank one relative to dense.
  **D10, D19, D20 and D25** lost complete evidence at rank one relative to dense.
- **D17** recovered complete evidence in the top three relative to dense. The
  Birmingham tuition evidence moved from fourth to second.
- **D24** lost complete evidence in the top five relative to dense. The required
  York passage ranked 4th in dense and 13th in FTS. It missed the fused top five
  even at candidate depth 17, when both methods contributed to its score.

Compared with FTS, no question gained or lost complete evidence at depths one,
three or five. All 90 fused rankings were independently reproduced from the two
candidate lists using exact fractions.

## Runtime and interpretation

Each arm used a fresh process and migrated database on the same Docker Desktop
WSL2 host. The runner used Linux, Python 3.12.14 and ONNX Runtime 1.32.0. The
database used PostgreSQL 17.10 and pgvector 0.8.2. Each arm ran one warm-up pass
and five serial repetitions, for 150 timed queries. Compare runtime within this
run since Phase 5 used a native Windows runner.

At depth 10, embedding took 14.80 ms P50 and the combined SQL, row
materialisation and fusion stage took 2.63 ms P50. Peak process RSS was
74.7 MiB for FTS, 294.3 MiB for dense, and 293.4–300.2 MiB across RRF depths.
RRF uses the existing lexical and dense storage.

Keep RRF as an experimental arm. On this corpus it incurred most of the dense
cost and matched FTS quality at all tested depths. Depth 10 is a reproducible
CLI default for further experiments. The next experiment can isolate explicit
programme and audience scope and then test whether reranking improves the
remaining comparison cases. The corpus is small, programme groups repeat, and
independent human review of the labels is pending.
