"""Shared PostgreSQL connection settings for imports and migrations."""

from sqlalchemy import URL, Engine, create_engine, make_url

from university_intelligence.config import Settings


def database_url(settings: Settings) -> URL:
    return make_url(str(settings.database_url)).set(drivername="postgresql+psycopg")


def make_engine(settings: Settings) -> Engine:
    return create_engine(
        database_url(settings),
        connect_args={"connect_timeout": settings.database_timeout_seconds},
        pool_pre_ping=True,
    )
