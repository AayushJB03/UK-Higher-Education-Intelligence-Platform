# Phase 6 cross-encoder reranking

See the [comparison report](REPORT.md) for the measured results. This experiment
compares scoped FTS and exact BGE dense search with the same candidate lists
rescored by MiniLM. Each first-stage ranker returns up to five passages. The
reranker scores every query and passage pair, using the passage heading and
body together, and sorts by descending raw relevance logit. Equal scores keep
their first-stage order.

## Pinned MiniLM artifacts

Use the publisher's float32 ONNX export of
[MS MARCO MiniLM-L6-v2](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2)
at revision `233902d25c440f23af6f7d6e94d2946bac0bee0a`. Save
[`model.onnx`](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2/resolve/233902d25c440f23af6f7d6e94d2946bac0bee0a/onnx/model.onnx)
and [`tokenizer.json`](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2/resolve/233902d25c440f23af6f7d6e94d2946bac0bee0a/tokenizer.json)
under those filenames in a local directory outside the checkout. The runtime
checks both hashes before loading. The CPU session uses one thread for each
ONNX thread-pool setting. Tokenization uses paired inputs, longest-first
truncation at 512 tokens and dynamic padding, with at most eight pairs per
inference batch.

## Reproduce

Use the [pinned BGE artifacts](../../phase5/README.md#reproduce) for the dense
arms. Use a fresh process and a fresh migrated database for each arm. All four
arms use the [existing programme and audience annotations](../scope/development-scopes.json)
to scope the same frozen development questions.

```sh
uv sync --locked --group dense
uv run --locked --group dense alembic upgrade head
uv run --locked --group dense python -m university_intelligence.retrieval.compare fts benchmarks/phase4/corpus.json benchmarks/phase4/development.json --commit <full-git-sha> --scopes benchmarks/phase6/scope/development-scopes.json --scope-mode both --reranker-dir <minilm-model-dir>
```

Omit `--reranker-dir` for the FTS baseline. For both dense variants replace
`fts` with `dense` and add `--model-dir <bge-model-dir>`. A warm-up pass
precedes five timed serial passes. The runner records query embedding, SQL
and row materialisation, and reranking timings separately. Model loading and
indexing are measured outside warm query latency.

## Try reranking

After indexing the corpus, add `--reranker-dir` to any retrieval search command.
The flag rescores the returned candidates and retains passage IDs and
provenance. The `score` field then contains the raw cross-encoder logit.

```sh
uv run --locked --group dense python -m university_intelligence.retrieval search <corpus-id> "York MSc AI international tuition" --programme york/york-ai --audience international_incl_eu --reranker-dir <minilm-model-dir>
```
