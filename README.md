# UK Higher Education Intelligence Platform

An evidence-grounded research platform for UK postgraduate programmes. The initial scope is AI-related taught MSc offerings at Leeds, Birmingham and York. The working application currently reports API and database readiness.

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
