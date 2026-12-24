# Phase 4 · Lexical retrieval

An inverted index maps a term to the passages that contain it. For example, the English lexeme for “fees” can point to tuition and application-fee passages. The index saves work when the term appears in only a small part of the corpus. A common term can still match most passages.

The migration stores a generated `tsvector` per passage. PostgreSQL's English text configuration normalises words and removes common stop words. Headings and body text have different weights, and their positions remain available. The search command converts a question to distinct lexemes, ORs them to select candidates, and uses `ts_rank_cd` to reward matching terms that appear close together. This is PostgreSQL cover-density ranking. BM25 would additionally use corpus-wide document frequency and document-length adjustments.

With a usable inverted index, candidate retrieval depends on the posting lists these query terms touch. Ranking still examines eligible matches, and selecting a sorted top k costs work beyond matching. PostgreSQL can prefer another access path when the corpus is small. The strongest baseline tests therefore check both index construction and relevant retrieval behavior.

Question scopes explain why the hit rate and complete-evidence metrics differ. For a three-programme comparison, one correct passage produces a hit but supplies only one third of the required evidence. In the initial run, D24 hit at rank one and still missed York from its top five.

## Exercise

1. Run the query `York AI tuition` with the frozen corpus, then repeat it with the explicit `--university york` filter. Compare the evidence references.
2. Look up D24 in the run and find its required passages in the development labels. Calculate Recall@5 and Complete@5 by hand.
3. Explain why an unanswerable deposit question can retrieve a tuition passage. Identify the difference between matching words and establishing scope.

[CLI setup](../../README.md#search-the-frozen-lexical-corpus) · [Initial development report](../../benchmarks/phase4/REPORT.md) · [PostgreSQL text-search ranking](https://www.postgresql.org/docs/17/textsearch-controls.html)
