# Phase 1 · Reproducible environments and health checks

## How a request reaches PostgreSQL

The React view fetches `/readyz`. In local development and preview, Vite proxies the request to FastAPI at port 8000. `create_app` loads typed settings at startup and registers two probes. `health` can answer as long as the API can run a handler. `ready` calls `check_database`, which opens an authenticated connection, issues `SELECT 1` and closes the connection on exit. A driver error yields HTTP 503 and a short public response. The browser differentiates that structured result from a transport or unexpected response.

The probe performs one connection and one SQL round trip. It needs O(1) work relative to the number of database rows, though DNS, connection setup and network latency still affect wall-clock cost. A probe that only checks a TCP socket would miss credential and database-name failures. A pooled connection would reduce authentication overhead, but an existing connection may mask the ability to establish a new one. Use the two signals separately in operation.

## What the checks establish

- uv and npm lockfiles specify resolved dependencies so clean installs can be reproduced. A lockfile does not preserve your operating system, Docker image updates or remote package availability.
- Ruff checks formatting and lint rules. Strict mypy and TypeScript check static contracts. Pytest exercises typed configuration, HTTP responses, real connectivity and one unavailable connection.
- The real PostgreSQL test verifies the connection and pgvector availability. Schema migrations and persistence behaviour will require their own integration tests.
- The local browser smoke check exercised loading, live readiness, simulated failures and retry recovery. The GitHub Actions frontend job builds the bundle.

## Exercise and interview prompts

1. Start the application using the [README](../../README.md). Stop only the local PostgreSQL service, check both API probes, then restart the database and retry from the browser. Record the status code and payload before, during and after the outage.
2. Explain how package constraints and lockfiles work together. What could change in a clean install if you removed the lockfile?
3. Explain why the readiness probe opens a new connection and why the app does not expose the database driver's error.
4. Sketch how you would change readiness if the API later depended on a specific schema migration as well as database connectivity.

[uv locking and syncing](https://docs.astral.sh/uv/concepts/projects/sync/) · [Docker Compose startup order](https://docs.docker.com/compose/how-tos/startup-order/) · [HTTPX ASGI transport](https://www.python-httpx.org/advanced/transports/#asgi-transport)
