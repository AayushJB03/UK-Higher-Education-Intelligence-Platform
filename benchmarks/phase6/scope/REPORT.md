# Phase 6 · Programme and applicant-audience filtering

Supplying both scopes improved first-rank hits for all three rankers. Combined
scope recovered complete evidence in the top five for all 26 questions with
judged evidence. Dense and RRF also had all 26 complete at rank three. FTS
had 25 complete at rank three, with the remaining evidence appearing at rank
four on the three-university comparison.

## Results

Each cell in the run column links to the configuration, per-question rankings
and timing data for that arm. Quality counts use the 26 questions with judged
evidence, including two with unanswerable parts.

| Ranker | Supplied scope | Hit@1 | Complete@3 | Complete@5 | Warm P95 | Run |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| FTS | None | 22/26 | 25/26 | 25/26 | 1.589 ms | [JSON](fts-unfiltered-run.json) |
| FTS | Programme | 25/26 | 25/26 | 25/26 | 1.775 ms | [JSON](fts-programme-run.json) |
| FTS | Audience | 23/26 | 25/26 | 25/26 | 2.065 ms | [JSON](fts-audience-run.json) |
| FTS | Both | 26/26 | 25/26 | 26/26 | 0.698 ms | [JSON](fts-both-run.json) |
| Dense | None | 24/26 | 24/26 | 26/26 | 31.164 ms | [JSON](dense-unfiltered-run.json) |
| Dense | Programme | 25/26 | 26/26 | 26/26 | 29.243 ms | [JSON](dense-programme-run.json) |
| Dense | Audience | 25/26 | 25/26 | 26/26 | 23.052 ms | [JSON](dense-audience-run.json) |
| Dense | Both | 26/26 | 26/26 | 26/26 | 31.082 ms | [JSON](dense-both-run.json) |
| RRF | None | 22/26 | 25/26 | 25/26 | 33.143 ms | [JSON](rrf-unfiltered-run.json) |
| RRF | Programme | 25/26 | 25/26 | 26/26 | 34.145 ms | [JSON](rrf-programme-run.json) |
| RRF | Audience | 23/26 | 25/26 | 25/26 | 25.681 ms | [JSON](rrf-audience-run.json) |
| RRF | Both | 26/26 | 26/26 | 26/26 | 30.501 ms | [JSON](rrf-both-run.json) |

- **Programme scope** moved the plain York AI MSc evidence from second to first
  for FTS and RRF on D19, D20 and D25. York AI with Large Language Models was
  excluded.
- **Audience scope** moved the correct Leeds deadline from second to first on
  D10 for FTS and RRF, and on D08 for dense. The questions ask for different
  applicant groups.
- **Combined scope** recovered the missing York tuition for FTS and RRF on the
  three-university comparison D24. York reached ranks four and three,
  respectively. Dense already found all three passages in the top five and
  moved the full evidence set into the top three.
- **Missing or wrong-year evidence** still produced results on all four
  wholly unanswerable questions in every arm. On D28, both filters still
  allowed the 2027 York fee in response to a 2028/29 request. Entry year and
  requested fact type were outside this experiment.

## Protocol and interpretation

The runs used code commit `ca7ff52b71c8d958fc8f5c9b2cb88c689a9c19e8`, the
same 17 passages and 30 development questions as the preceding RRF
experiment. The [scope annotations](development-scopes.json) were committed
before the runs. They supply a programme or institution-level target for all
30 questions and an audience constraint for 17. Query wording, labels and
ranker settings stayed fixed. All three unfiltered reruns reproduced the
previous Phase 6 rankings. Independent checks reconstructed all 360 rankings
from full candidate lists and recomputed the reported hit, recall and
complete-evidence counts. The 15 held-out questions remain unscored.

The local Docker Desktop Linux runner used Python 3.12.14, PostgreSQL 17.10,
pgvector 0.8.2 and the Phase 5 pinned BGE model. Each arm warmed once and ran
150 timed queries in a fresh process against a fresh migrated database. The
timings include query encoding where applicable and applying the scope to
the database query. The sample describes local serial execution over a small
corpus. It leaves the cost and accuracy of automatically resolving scope
unmeasured.

Use combined-scope FTS and dense as the main baselines for reranking. FTS
covered every judged question at depth five with the lowest measured warm P95.
Dense achieved complete evidence at depth three, and RRF matched that coverage.
Broader policy evidence and ambiguous applicant groups need separate evaluation
before treating strict scope as a general default. The small corpus, repeated
programme groups and pending independent label review limit generalisation.
