# UK Higher Education Intelligence Platform

An evidence-grounded research platform for UK postgraduate programmes. The initial scope is AI-related taught MSc offerings at Leeds, Birmingham and York. The application reports service readiness and includes a command-line tool for ingesting official-source metadata.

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
