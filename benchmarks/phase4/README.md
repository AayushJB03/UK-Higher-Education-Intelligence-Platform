# Phase 4 retrieval benchmark

The frozen corpus has 17 generated passages from seven official source representations. Each passage contains a single structured fact with its source URL, observation time, version fingerprint, evidence locators and extraction version. This corpus tests retrieval over structured evidence. It does not measure recall over all pages in the source registry. Source content can change after a snapshot. The corpus keeps derived facts and provenance, with no copied page bodies.

## Splits and labels

- [Development](development.json) contains 30 questions. It is the only split the Phase 4 evaluator scores.
- [Held-out](held_out.json) contains 15 questions. It reserves the Leeds conversion course, Birmingham standalone AI MSc and York AI with Large Language Models fee row. York's fee schedule is shared at source level and split by row. Equivalent or related questions stay in the same group, and no gold passage appears in both splits.
- Each expected unit records its factual value or policy meaning and the exact qualifying passage. Comparisons require all their listed passages. Missing and partial cases name the unresolved unit. Unjudged passages count as nonrelevant for this run.
- The labels were checked against the frozen facts and their official provenance during authoring. Independent human review is pending. The benchmark is exploratory, with repeated questions over a small set of facts. The held-out questions are public in this repository and should stay out of future tuning.

## Reproduce

With PostgreSQL running and the dependencies synced, apply migrations and evaluate the supplied corpus and development labels. Use an empty benchmark database for comparable index size and load measurements. Set `UKHE_DATABASE_URL` to select that database. Replace `<commit-sha>` with the full evaluated Git commit.

```sh
uv run --locked alembic upgrade head
uv run --locked python -m university_intelligence.retrieval.evaluate benchmarks/phase4/corpus.json benchmarks/phase4/development.json --commit <commit-sha>
```

The evaluator emits JSON with macro ranking metrics, counts, per-question ranked IDs, latency, index size, corpus hash and environment metadata. It makes one warm-up pass followed by five timed passes in one connection by default. Each run measures the SQL call and result materialisation, excluding corpus loading and connection checkout from per-query latency. It reports index load time when it inserts the corpus.

See the [initial development report](REPORT.md) and [recorded run](development-run.json).

The algorithm matches any distinct English-stemmed query term. PostgreSQL uses a generated `tsvector` with A-weighted headings and B-weighted bodies. The GIN index supports matching, and `ts_rank_cd` orders matched passages by cover density. Ties use the passage ID in the C collation. The evaluator supplies no metadata filters. A very small corpus may be faster to scan directly, which is a planner decision. [PostgreSQL ranking controls](https://www.postgresql.org/docs/17/textsearch-controls.html) · [PostgreSQL text-search indexes](https://www.postgresql.org/docs/17/textsearch-indexes.html)
