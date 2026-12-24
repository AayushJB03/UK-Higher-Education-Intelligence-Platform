from collections.abc import Iterator
from os import environ
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine

from university_intelligence.config import Settings
from university_intelligence.persistence.db import database_url


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def isolated_database() -> Iterator[Engine]:
    if environ.get("UKHE_TEST_POSTGRES") != "1":
        pytest.skip("requires the local PostgreSQL service")
    settings = Settings()
    url = database_url(settings)
    admin = create_engine(url, isolation_level="AUTOCOMMIT")
    name = f"test_ukhe_{uuid4().hex}"
    with admin.connect() as connection:
        connection.exec_driver_sql(f'CREATE DATABASE "{name}"')
    engine = create_engine(url.set(database=name), connect_args={"connect_timeout": 2})
    try:
        yield engine
    finally:
        engine.dispose()
        with admin.connect() as connection:
            connection.exec_driver_sql(f'DROP DATABASE "{name}"')
        admin.dispose()


@pytest.fixture
def migrated_database(isolated_database: Engine) -> Engine:
    with isolated_database.begin() as connection:
        command.upgrade(
            Config("alembic.ini", attributes={"connection": connection}), "head"
        )
    return isolated_database
