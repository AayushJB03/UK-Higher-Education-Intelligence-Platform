# Phase 6 programme and applicant-audience filters

See the [comparison report](REPORT.md) for the measured results.

The experiment compares unfiltered, programme-only, audience-only and combined
retrieval with full-text search, exact BGE cosine and RRF. Every arm uses the
same frozen corpus, query text, labels and top-five evaluation as the
[RRF benchmark](../README.md). RRF uses 10 candidates per method and a rank
constant of 60 in all four arms.

The [scope annotations](development-scopes.json) supply explicit filters for
each development question. They represent a user's selected scope or a correctly
resolved query scope. The experiment measures retrieval with those inputs.
Programme targets are university-qualified and include explicit
`university/policy` targets for institution-level questions and comparisons.
Multiple targets within either dimension are alternatives. When both
dimensions are supplied, both must match before the ranker applies its candidate
limit.

Audience selectors match corpus codes exactly. The annotations allow
`international` and `international_incl_eu` for general international
requests. They allow `home` and `home_or_online` for general home requests.
Where a question specifically asks for EU inclusion or for the combined home
and online policy, the annotation uses the corresponding explicit code. D08
and D10 use UK and overseas wording as cues for the benchmark's requested
applicant group. Real fee status would need separate evidence. Passages with
unspecified audience remain eligible when no audience filter is supplied.

## Reproduce

Use the [Phase 5 model setup](../../phase5/README.md#reproduce). For each arm,
start a fresh process against a fresh disposable PostgreSQL database, apply
migrations, then run the comparison with the full code commit SHA.

```sh
uv sync --locked --group dense
uv run --locked --group dense alembic upgrade head
uv run --locked --group dense python -m university_intelligence.retrieval.compare rrf benchmarks/phase4/corpus.json benchmarks/phase4/development.json --commit <full-git-sha> --model-dir <local-model-dir> --candidate-depth 10 --scopes benchmarks/phase6/scope/development-scopes.json --scope-mode both
```

Repeat with `--scope-mode programme` and `--scope-mode audience`, and omit
both scope options for the unfiltered run. For dense, replace `rrf` with
`dense` and omit `--candidate-depth`. For FTS, use `fts` and omit both
`--model-dir` and `--candidate-depth`. Each run uses one warm-up pass and five
timed serial passes. Timings include applying the supplied scope to the
retrieval query.

## Try an explicitly scoped query

After [dense indexing](../../../README.md#search-with-dense-embeddings), pass
one or more `--programme UNIVERSITY/KEY` and `--audience CODE` options.
The same flags work with `search`, `dense-search` and `hybrid-search`.

```sh
uv run --locked --group dense python -m university_intelligence.retrieval hybrid-search <corpus-id> "York MSc AI international tuition" --model-dir <local-model-dir> --programme york/york-ai --audience international_incl_eu
```
