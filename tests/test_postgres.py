import os
from socket import socket

import psycopg
import pytest
from httpx import ASGITransport, AsyncClient
from pydantic import PostgresDsn

from university_intelligence.api import create_app
from university_intelligence.config import Settings

pytestmark = pytest.mark.anyio


@pytest.mark.skipif(
    os.environ.get("UKHE_TEST_POSTGRES") != "1",
    reason="requires the local PostgreSQL service",
)
async def test_readiness_against_postgres() -> None:
    settings = Settings()
    transport = ASGITransport(app=create_app(settings))

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/readyz")
        assert response.status_code == 200
        assert response.json() == {"status": "ready"}

    with psycopg.connect(str(settings.database_url), connect_timeout=2) as connection:
        row = connection.execute(
            "SELECT default_version FROM pg_available_extensions WHERE name = %s",
            ("vector",),
        ).fetchone()
        assert row is not None


async def test_readiness_when_postgres_is_unreachable() -> None:
    with socket() as closed_port:
        closed_port.bind(("127.0.0.1", 0))
        port = closed_port.getsockname()[1]
        url = PostgresDsn(f"postgresql://127.0.0.1:{port}/ukhe")
        transport = ASGITransport(app=create_app(Settings(database_url=url)))

        async with AsyncClient(transport=transport, base_url="http://test") as client:
            assert (await client.get("/readyz")).status_code == 503
            assert (await client.get("/healthz")).status_code == 200
