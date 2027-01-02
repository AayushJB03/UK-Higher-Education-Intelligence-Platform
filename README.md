# UK Higher Education Intelligence Platform

An evidence-grounded research platform for UK postgraduate programmes. The initial scope is AI-related taught MSc offerings at Leeds, Birmingham and York. The project includes service readiness, official-source ingestion, and PostgreSQL storage for evidence-backed facts.

## Start locally

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), Node.js 24 and Docker with the Compose plugin. Run these commands from the repository root with Docker running. The first sync can install Python 3.12.

```sh
uv sync --locked
docker compose up -d --wait postgres
uv run --locked uvicorn university_intelligence.api:create_app --factory --host 127.0.0.1 --port 8000
```

In a second terminal, from the repository root:

```sh
cd web
npm ci
npm run dev
```

Open the [status page](http://localhost:5173) or the [API documentation](http://127.0.0.1:8000/docs). The page uses Vite's local proxy to reach the API on port 8000. `GET /healthz` reports that the API is running. `GET /readyz` reports whether the API can execute a query against PostgreSQL and returns 503 on failure.

The default database listens only on loopback port 5432 with disposable local credentials. Copy [.env.example](.env.example) to `.env` if you need to override settings. If port 5432 is already occupied, add `UKHE_POSTGRES_PORT=5433` to `.env` and change the port in `UKHE_DATABASE_URL` to match before starting the services.

## Verify the foundation

```sh
uv lock --check
uv run --locked ruff check university_intelligence tests
uv run --locked ruff format --check university_intelligence tests
uv run --locked mypy
uv run --locked pytest
```

With PostgreSQL running, set `UKHE_TEST_POSTGRES=1` in your shell to include the authenticated database and pgvector check. For PowerShell, run `$env:UKHE_TEST_POSTGRES = '1'` and then `uv run --locked pytest`. For Bash, run `UKHE_TEST_POSTGRES=1 uv run --locked pytest`.

Run `npm run build` from `web` to type-check and produce the frontend bundle. With the API running, `npm run preview` serves the build locally. Use Ctrl+C to stop the dev servers and `docker compose stop postgres` to stop the local database while retaining its volume.

GitHub Actions runs the backend checks on Windows and Linux, starts PostgreSQL for the Linux integration test, and builds the frontend on Linux. See the [roadmap](docs/ROADMAP.md), the [Phase 1 learning note](docs/learning/01-development-foundation.md), and the [engineering log](docs/ENGINEERING_LOG.md).

## Ingest official sources

From the repository root, run `uv sync --locked` and then:

```sh
uv run --locked python -m university_intelligence.ingestion list
uv run --locked python -m university_intelligence.ingestion fetch --source L01 --source B01 --source Y01
uv run --locked python -m university_intelligence.ingestion fetch --university york
```

`fetch` without options checks all 25 registered pages. It checks robots, uses bounded requests and revalidates previously fetched pages when the site provides a validator. Its output and run journal are JSON Lines. An unsuccessful source check yields a nonzero exit code after processing the remaining sources. Successful results include `fetched`, `unchanged`, `markup_changed`, `content_changed`, and `not_modified`. A changed fingerprint is a signal for later review.

The default state directory is `%LOCALAPPDATA%/ukhe-intelligence` on Windows or `$XDG_STATE_HOME/ukhe-intelligence` on Linux, with `~/.local/state/ukhe-intelligence` as the Linux fallback. Set `--state-dir` before the subcommand to use a different private directory outside the checkout. `sources/` holds the last accepted live metadata per source and `runs/` holds run journals. The CLI takes a single writer lock per state directory.

For HTML you are authorised to retain, use offline replay:

```sh
uv run --locked python -m university_intelligence.ingestion replay Y03 /path/to/authorised.html
```

Live collection keeps metadata and fingerprints. Replay keeps private raw and parsed copies under `blobs/` and `replays/`, with no site requests. Use the [source registry](docs/SOURCE_REGISTRY.md) for access and retention decisions and the [Phase 2 learning note](docs/learning/02-ingestion.md) for a synthetic example.

## Store structured facts in PostgreSQL

With the local PostgreSQL service running, apply migrations and import the seven supported sources. Add `--source L01 --source B01 --source Y03` to the fetch command to try one source per university.

```sh
uv run --locked alembic upgrade head
uv run --locked python -m university_intelligence.persistence fetch
uv run --locked python -m university_intelligence.persistence show --source Y03
```

Imports preserve the source URL, title, version, observation time, typed value, applicable scope and evidence locators. The output is JSON Lines. A successful read reflects the current accepted observation for each source. An unexpected source layout produces a failed outcome while the earlier accepted batch remains queryable. Live imports fetch the reviewed pages into memory and retain facts and fingerprints in PostgreSQL.

To test a local document, provide an authorised HTML file and its ISO 8601 observation time. Replay facts are available under their own mode.

```sh
uv run --locked python -m university_intelligence.persistence replay Y03 /path/to/authorised.html --observed-at 2026-12-24T00:00:00Z
uv run --locked python -m university_intelligence.persistence show --mode replay --source Y03
```

Run `uv run --locked alembic check` after upgrading to check for schema drift. Setting `UKHE_TEST_POSTGRES=1` includes the migration, concurrent import and rollback tests. The [Phase 3 learning note](docs/learning/03-evidence-persistence.md) describes the tables, coverage and a replay exercise.

## Search the frozen lexical corpus

Apply migrations, then load the supplied corpus and use the returned `corpus_id` for search.

```sh
uv run --locked alembic upgrade head
uv run --locked python -m university_intelligence.retrieval index benchmarks/phase4/corpus.json
uv run --locked python -m university_intelligence.retrieval search <corpus-id> "York AI tuition" --university york
```

The search command emits JSON Lines with ranked passages and evidence references. The `freeze` subcommand exports a new snapshot from current live facts. See the [benchmark guide](benchmarks/phase4/README.md) for the development and held-out questions and the reproduction command.

## Search with dense embeddings

Install the [pinned model files](benchmarks/phase5/README.md#reproduce) in a local directory, sync the dense group and apply migrations.

```sh
uv sync --locked --group dense
uv run --locked --group dense alembic upgrade head
uv run --locked --group dense python -m university_intelligence.retrieval dense-index benchmarks/phase4/corpus.json --model-dir <local-model-dir>
uv run --locked --group dense python -m university_intelligence.retrieval dense-search <corpus-id> "York AI tuition" --model-dir <local-model-dir>
```

Use the corpus ID from the index output. The [Phase 5 benchmark guide](benchmarks/phase5/README.md) explains the CPU encoder and how to reproduce the dense and lexical measurements.

## Search with hybrid retrieval

After dense indexing, fuse full-text and exact cosine rankings for the same
corpus.

```sh
uv run --locked --group dense python -m university_intelligence.retrieval hybrid-search <corpus-id> "York AI tuition" --model-dir <local-model-dir> --university york
```

The command retrieves 10 candidates per method by default and accepts
`--candidate-depth` to change that pool. See the
[Phase 6 benchmark guide](benchmarks/phase6/README.md) and
[results](benchmarks/phase6/REPORT.md). See also the [scope experiment](benchmarks/phase6/scope/REPORT.md) and [cross-encoder experiment](benchmarks/phase6/rerank/REPORT.md).

## Grounded QA (Phase 7, structured baseline)

Run the first QA increment against the frozen corpus without PostgreSQL or a
model server:

```sh
uv run --locked python -m university_intelligence.qa benchmarks/phase4/corpus.json benchmarks/phase7/example-request.json
```

The example requests York MSc AI tuition for 2027 and 2028. It returns a
partial answer: the 2027 claim includes its original fee basis, applicant scope,
source locator and observation timestamp; the 2028 request abstains.
The JSON input contains explicit fact slots. A null year or audience matches
only undated or unspecified evidence, not arbitrary values. The programme key
`policy` requests an institution-level policy. The optional repeatable
`--candidate` argument restricts claim evidence to trusted ranked IDs, without
hiding conflicting records elsewhere in the corpus. The snapshot is historical,
not a live freshness check.

See the [Phase 7 learning note](docs/learning/07-grounded-qa.md) for scope
resolution, live model verification and answer evaluation.

### Optional local model-assisted evidence selection

Start Ollama locally and use the name of a model already installed on the
machine (inspect with `ollama list`). Replace the example model name as needed.

```sh
uv run --locked python -m university_intelligence.qa benchmarks/phase4/corpus.json benchmarks/phase7/example-request.json --ollama-model qwen2.5:3b
```

The model-assisted output wraps the same grounded answer with `model_status`
and `context_bytes`. The default context payload is capped at 4096 UTF-8 bytes
and 20 whole evidence records; `--context-bytes` accepts 64-8192. This is a
payload-byte limit, not a tokenizer measurement. Only scope-validated records
are sent to the loopback Ollama chat endpoint. The model selects evidence IDs
through a JSON schema rather than writing factual claims. Every selected ID
must occur in the packed context, and each answerable slot must remain supported.
On model failure, invalid selection, or insufficient context budget, the
original deterministic answer is preserved. No model download is triggered by
the application. A deployment must ensure the Ollama instance uses local
models, not remote aliases. The response schema limits the model to the
evidence IDs in its context. The application validates the selection again
before rendering any claim.

Open-ended natural-language scope resolution and live model quality evaluation are not
part of this increment.

## Results and reproducibility

The [research and engineering results overview](docs/RESULTS.md) links all
benchmark reports and raw runs. The [Phase 7 verification report](benchmarks/phase7/REPORT.md)
includes the structured QA and controlled model smoke outputs, reproduction
commands, test counts and known limitations.

## Increment 7.3 - Narrow natural-language question resolution

Ask a single supported fact in ordinary language rather than supplying JSON:

```powershell
uv run --locked python -m university_intelligence.qa benchmarks/phase4/corpus.json --question "What is the tuition fee for MSc AI at York for international including EU applicants in 2027?"
```

The resolver supports tuition, application fees, IELTS requirements and
application deadlines for the three initial universities. It matches an
allowlisted grammar with an explicit programme (or institutional policy),
entry year and applicant category. For institutional application fee/deadline
queries, omitting the programme selects institution-level policy; it does not
assert that a policy applies to every programme. Use "unspecified" and
"in undated" when explicitly requesting source evidence without audience or
year scope. The response includes the resolution and either a grounded answer
or clarification issues. The optional Ollama selector can be enabled with
the same CLI flag after successful resolution.

A nationality description alone cannot establish fee status. "International"
and "international including EU" stay distinct evidence scopes; no equivalence
is silently inferred. Month-specific intake or academic year ranges require
clarification because facts encode entry year only. Ambiguous programme names,
unsupported facts and extra instructions do not produce claims. This is a
narrow single-fact grammar, not open-ended language understanding.

Reproduce the [question smoke outputs](benchmarks/phase7/question-smoke.json):

```powershell
uv run --locked python -m benchmarks.phase7.question_smoke
```

### Development QA benchmark

```powershell
uv run --locked python -m benchmarks.phase7.evaluate_qa
```

The [Phase 7 report](benchmarks/phase7/REPORT.md) includes the original
natural-language baseline, gold-scope diagnostic replay, explicit
abstention tests and exact citation metrics. The original development
questions exposed zero grammar coverage. Gold-scope replay measures
answer-gate behaviour, not unrestricted natural-language QA accuracy.

### Increment 7.5 - Tuition comparisons and broader question phrasing

Questions can request multiple programme fees for a shared year and applicant
category, or compare home and international rates for one programme. Each
requested fee receives its own evidence-backed result or abstention.

```sh
uv run --locked python -m university_intelligence.qa benchmarks/phase4/corpus.json --question "Compare 2027 international tuition for Leeds Advanced Computer Science AI and Birmingham AI and Machine Learning MSc."
```

The expanded grammar also accepts additional phrasings for tuition, billing
basis, application deadlines and general postgraduate taught application fees.
See the [development results](benchmarks/phase7/REPORT.md#increment-75---expanded-question-coverage)
for coverage and remaining gaps.

### Increment 7.6 - Published IELTS requirements

Ask for overall or component scores, or compare published requirements.

```sh
uv run --locked python -m university_intelligence.qa benchmarks/phase4/corpus.json --question "Compare IELTS requirements for Leeds Computer Science with AI and Birmingham AI."
```

If you omit the year, each programme must have exactly one applicable year
scope in the snapshot. The reply carries the source dates or undated scopes
for each result. A question about an English-medium degree waiver can return
the published IELTS scores and flag the waiver question as unresolved.
See the [development results](benchmarks/phase7/REPORT.md#increment-76---published-ielts-requirements).

### Phase 7 verification

The [closeout report](benchmarks/phase7/REPORT.md#phase-7-closeout) records the
live local Ollama run, controlled safety and fallback checks, and replay of
saved rankings through the natural-language path. The structured CLI works
without a model. Held-out scoring is scheduled for Phase 13.
