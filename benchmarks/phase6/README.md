# Phase 6 reciprocal rank fusion

See the [report](REPORT.md) for the comparison and the per-question examples.
The [scope follow-up](scope/REPORT.md) compares explicit programme and
applicant-audience filters on the same development set.
The [reranking follow-up](rerank/REPORT.md) measures MiniLM rescoring against
both scoped baselines.
All five runs use the Phase 4 frozen corpus and development labels. They search
without scope filters and return at most five passages. The baseline arms use
full-text search and exact BGE cosine search. RRF takes 5, 10 or 17 candidates
from each method, merges by passage ID and sums `1 / (60 + rank)` for each
method that returned the passage. Ranks start at one. Equal scores sort by
passage ID.

## Reproduce

Set up the [pinned BGE artifacts](../phase5/README.md#reproduce) and the locked
dense dependency group. Point `UKHE_DATABASE_URL` to a fresh disposable database
for each arm and apply migrations before running the command. Use a fresh
process for every arm. Supply the full Git SHA of the code under test.

```sh
uv sync --locked --group dense
uv run --locked --group dense alembic upgrade head
uv run --locked --group dense python -m university_intelligence.retrieval.compare fts benchmarks/phase4/corpus.json benchmarks/phase4/development.json --commit <full-git-sha>
uv run --locked --group dense python -m university_intelligence.retrieval.compare dense benchmarks/phase4/corpus.json benchmarks/phase4/development.json --commit <full-git-sha> --model-dir <local-model-dir>
uv run --locked --group dense python -m university_intelligence.retrieval.compare rrf benchmarks/phase4/corpus.json benchmarks/phase4/development.json --commit <full-git-sha> --model-dir <local-model-dir> --candidate-depth 5
```

Repeat the RRF command in fresh databases with candidate depths 10 and 17.
Each process warms up once and then runs five serial repetitions. RRF reports
query embedding separately from the combined SQL, row materialisation and
fusion stage. The JSON includes the rankings and the development label hash.

## Try hybrid search

Index the corpus with the [dense-index command](../../README.md#search-with-dense-embeddings).
Use the corpus ID from its output. Both candidate searches receive the same
optional university and entry-year filters. The output includes each passage's
provenance and its RRF score.

```sh
uv run --locked --group dense python -m university_intelligence.retrieval hybrid-search <corpus-id> "York AI tuition" --model-dir <local-model-dir> --candidate-depth 10 --university york --entry-year 2027
```
