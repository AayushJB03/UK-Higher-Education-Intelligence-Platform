# Phase 5 · Dense vectors and exact search

A dual encoder maps questions and passages separately to vectors. BGE represents each passage using the final hidden state of its first token. L2 normalisation divides each vector by its Euclidean length. For unit vectors, cosine similarity equals their dot product. If two vectors point in the same direction, the cosine is 1. pgvector's cosine distance is 1 minus the similarity, so the SQL query sorts from smallest distance upward.

In this project, the query gets the encoder's search instruction and the passage contains its heading and factual body. The encoder stores one 384-dimensional float32 vector per frozen passage. The raw float array needs 1,536 bytes per passage, with additional PostgreSQL tuple, vector and page overhead measured separately. The query uses the same model revision and encoding recipe as the stored vectors.

Exact ranking scores every eligible passage. With N eligible vectors of dimension d, cosine computation costs O(Nd) before top-k selection. The database can use the primary key to identify a corpus and model. HNSW adds a graph and has a build and memory cost. An approximate index should be compared against exact results and latency on the actual filtered workload. [BGE model card](https://huggingface.co/BAAI/bge-small-en-v1.5) · [pgvector indexing documentation](https://github.com/pgvector/pgvector#indexing)

Measure model startup, query encoding, and SQL materialisation separately. Only query encoding and SQL enter the warm query latency. Model and database resource measurements have different scopes, so keep process RSS, PostgreSQL backend allocation and persistent relation sizes separate.

## Exercise

1. Under the frozen corpus, query `York AI tuition` with both rankers and compare the evidence IDs and result order.
2. Find a wrong-year or missing fact in the development labels and explain why the closest dense passage could still be outside scope.
3. Pick a comparison question and work out how its Recall@5 differs from Complete@5. Explain what part of the application would need to ensure every requested programme is represented.

[Dense CLI](../../README.md#search-with-dense-embeddings) · [Benchmark protocol](../../benchmarks/phase5/README.md)
