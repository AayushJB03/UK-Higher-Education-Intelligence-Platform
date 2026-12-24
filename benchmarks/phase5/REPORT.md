# Phase 5 · Dense retrieval versus full-text search

Compared at code commit `b12c0bde0e4176260bcd659b151fbe3e272e5c7e` using the unchanged 17-passage Phase 4 corpus and 30 development questions. The FTS rerun reproduced every Phase 4 ranked passage ID in order. Both arms rank the full unfiltered corpus and share the scoring functions and passage IDs. The 15 held-out questions remain unscored. [FTS run](fts-run.json) · [Dense run](dense-run.json) · [Reproduction and model details](README.md)

## Retrieval quality

Metrics use the 26 questions with at least one judged passage. This includes two partially answerable questions. The other four are tracked separately.

| Metric | Phase 4 FTS rerun | BGE Small + exact cosine |
| --- | ---: | ---: |
| Hit@1 | 84.6% (22/26) | 92.3% (24/26) |
| Recall@1 | 72.4% | 80.1% |
| Recall@3 | 98.7% | 95.5% |
| Recall@5 | 98.7% | 100.0% |
| Precision@5 | 24.6% | 25.4% |
| Complete evidence@3 | 25/26 | 24/26 |
| Complete evidence@5 | 25/26 | 26/26 |
| MRR@5 | 0.923 | 0.962 |
| nDCG@5 | 0.934 | 0.958 |
| Wholly unanswerable queries with results | 4/4 | 4/4 |

- **D19, D20, and D25** moved the correct York AI MSc passage from second to first. The four paraphrase questions had the same 3/4 Hit@1 under both methods.
- **D24** recovered the missing York evidence at rank four. Leeds moved from rank two to rank five. The dense result completed this three-programme comparison at depth five.
- **D17** moved the required Birmingham passage from rank one to rank four. **D08** moved the correct Leeds home deadline from first to second. Similar meanings do not establish exact audience or programme applicability.

These results describe a small development corpus of derived fact passages. Questions reuse programme groups, and independent human review of the gold labels is pending. A returned passage on an unanswerable question is a retrieval result, so this experiment does not measure answer correctness or abstention.

## Latency and memory

Each method used a fresh benchmark process and database on Windows 11 with PostgreSQL 17.10 and pgvector 0.8.2 in Docker. After one warm-up pass, each method ran five serial passes across the 30 questions. Dense inference used one CPU thread for each ONNX thread-pool setting.

| Metric | FTS | Dense |
| --- | ---: | ---: |
| Warm query latency P50 / P95 | 4.148 / 6.879 ms | 81.608 / 178.989 ms |
| Query embedding P50 / P95 | — | 72.423 / 164.050 ms |
| SQL and row materialisation P50 / P95 | 4.148 / 6.879 ms | 8.119 / 28.181 ms |
| OS process peak RSS | 73.86 MiB | 283.80 MiB |
| Resident memory after the warm run | 72.83 MiB | 253.25 MiB |
| PostgreSQL backend contexts after the warm run | 2.09 MiB | 2.12 MiB |

Dense model startup took 2.590 s, including checksum verification and session creation. This is separate from warm query latency. Peak RSS covers the Python process over startup, indexing and search. The PostgreSQL figures are snapshots of allocation contexts in the benchmark's single connection. They exclude shared buffers and do not measure server-wide peak memory. Latency is a local observation for this run, with no production throughput claim.

## Index and build size

| Persistent storage | Size |
| --- | ---: |
| FTS GIN index | 24 KiB |
| Shared passage relation including its indexes | 104 KiB |
| Dense vector-search index | 0 KiB |
| Dense relational primary-key indexes combined | 32 KiB |
| Dense embedding and collection relations, including indexes | 112 KiB |
| Stored vector values for 17 passages, including vector headers | 25.63 KiB |

Exact search stores vectors and uses relational indexes to select the corpus and encoder. The dense relations are additional to the shared passage relation. The lexical build took 103.6 ms. Dense build took 1.746 s including shared corpus load, with 1.477 s spent encoding passages and 48.3 ms writing the dense collection.

On this run, dense ordering improved at rank one and recovered one more complete answer set at rank five, while FTS was faster and retained more complete sets at rank three. At this corpus size, query encoding was the dominant dense latency cost. A larger frozen corpus would be needed to measure when exact scanning becomes the bottleneck.
