# Phase 5 dense comparison

See the [comparison report](REPORT.md) for the measured results.

This experiment uses the Phase 4 frozen corpus and development labels as-is. The two methods return the same passage IDs and provenance fields. Each benchmark command runs one method in a fresh process, with one warm-up pass and five measured serial passes by default. Both methods search the entire corpus with top k set to five.

## Model and storage

The encoder uses the publisher's float32 ONNX model for BGE Small English v1.5 at revision `5c38ec7c405ec4b44b94cc5a9bb96e735b38267a`. The input is the full passage heading and body. For the query, use the model's search instruction. The 384-dimensional first-token embedding is L2-normalised. CPU inference uses one ONNX Runtime thread for each thread-pool setting, and passage encoding uses batches of eight with dynamic padding and a 512-token limit. The CLI verifies both artifact hashes before loading. [BGE model card](https://huggingface.co/BAAI/bge-small-en-v1.5/tree/5c38ec7c405ec4b44b94cc5a9bb96e735b38267a) · [ONNX Runtime Python API](https://onnxruntime.ai/docs/api/python/api_summary.html)

PostgreSQL keeps one vector per passage, corpus and encoder. The composite primary key is the only index on the embeddings table. Exact cosine computes the distance to every eligible vector and sorts by distance with a deterministic passage-ID tie break. With this corpus size, an ANN structure is unnecessary for the experiment. [pgvector exact and approximate search](https://github.com/pgvector/pgvector#indexing)

## Reproduce

Install the dense dependency group and put these two pinned files in a local directory outside the checkout using the specified filenames. [model.onnx](https://huggingface.co/BAAI/bge-small-en-v1.5/resolve/5c38ec7c405ec4b44b94cc5a9bb96e735b38267a/onnx/model.onnx) · [tokenizer.json](https://huggingface.co/BAAI/bge-small-en-v1.5/resolve/5c38ec7c405ec4b44b94cc5a9bb96e735b38267a/tokenizer.json)

```sh
uv sync --locked --group dense
uv run --locked --group dense alembic upgrade head
uv run --locked --group dense python -m university_intelligence.retrieval.compare fts benchmarks/phase4/corpus.json benchmarks/phase4/development.json --commit <full-git-sha>
uv run --locked --group dense python -m university_intelligence.retrieval.compare dense benchmarks/phase4/corpus.json benchmarks/phase4/development.json --commit <full-git-sha> --model-dir <local-model-dir>
```

Use a separate empty, migrated PostgreSQL database for each method to reproduce storage and first-load measurements. The command emits JSON including paired rankings, wall time broken down into query embedding and SQL plus row materialisation, resident process memory, backend memory contexts, and relation sizes. Process peak RSS records the OS high-water mark over the lifetime of the command. PostgreSQL memory-context values are snapshots for the connected backend, excluding shared buffers and other processes.

The 15 held-out questions are outside this evaluation.
