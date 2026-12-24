"""Process liveness and PostgreSQL readiness endpoints."""

from typing import Literal

import psycopg
from fastapi import FastAPI, Response, status
from pydantic import BaseModel

from university_intelligence.config import Settings


class Liveness(BaseModel):
    status: Literal["ok"] = "ok"


class Readiness(BaseModel):
    status: Literal["ready", "unavailable"]


def check_database(settings: Settings) -> None:
    timeout = settings.database_timeout_seconds
    with psycopg.connect(
        str(settings.database_url),
        connect_timeout=timeout,
        options=f"-c statement_timeout={timeout * 1000}",
        autocommit=True,
    ) as connection:
        connection.execute("SELECT 1")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings if settings is not None else Settings()
    app = FastAPI(title="UK Higher Education Intelligence Platform")

    @app.get("/healthz")
    def health(response: Response) -> Liveness:
        response.headers["Cache-Control"] = "no-store"
        return Liveness()

    @app.get(
        "/readyz",
        responses={status.HTTP_503_SERVICE_UNAVAILABLE: {"model": Readiness}},
    )
    def ready(response: Response) -> Readiness:
        response.headers["Cache-Control"] = "no-store"
        try:
            check_database(settings)
        except psycopg.Error:
            response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
            return Readiness(status="unavailable")
        return Readiness(status="ready")

    return app
