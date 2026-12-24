import psycopg
import pytest
from httpx import ASGITransport, AsyncClient

from university_intelligence import api
from university_intelligence.config import Settings

pytestmark = pytest.mark.anyio


async def test_healthy_process_serves_readiness(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    checked: list[Settings] = []
    monkeypatch.setattr(api, "check_database", checked.append)
    settings = Settings()
    transport = ASGITransport(app=api.create_app(settings))

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        live = await client.get("/healthz")
        assert live.status_code == 200
        assert live.json() == {"status": "ok"}
        assert checked == []

        ready = await client.get("/readyz")
        assert ready.status_code == 200
        assert ready.json() == {"status": "ready"}
        assert ready.headers["Cache-Control"] == "no-store"
        assert checked == [settings]


async def test_database_failure_does_not_take_down_liveness(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail(_settings: Settings) -> None:
        raise psycopg.OperationalError("internal connection details")

    monkeypatch.setattr(api, "check_database", fail)
    transport = ASGITransport(app=api.create_app(Settings()))

    async with AsyncClient(transport=transport, base_url="http://test") as client:
        ready = await client.get("/readyz")
        assert ready.status_code == 503
        assert ready.json() == {"status": "unavailable"}
        assert (await client.get("/healthz")).status_code == 200
