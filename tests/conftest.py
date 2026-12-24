from collections.abc import Iterator
from os import environ
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine
from sqlalchemy.schema import CreateSchema, DropSchema

from university_intelligence.config import Settings
from university_intelligence.persistence.db import database_url, make_engine


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def isolated_database() -> Iterator[Engine]:
    if environ.get("UKHE_TEST_POSTGRES") != "1":
        pytest.skip("requires the local PostgreSQL service")
    settings = Settings()
    admin = make_engine(settings)
    name = f"test_phase3_{uuid4().hex}"
    with admin.begin() as connection:
        connection.execute(CreateSchema(name))
    engine = create_engine(
        database_url(settings),
        connect_args={"options": f"-c search_path={name}", "connect_timeout": 2},
    )
    try:
        yield engine
    finally:
        engine.dispose()
        with admin.begin() as connection:
            connection.execute(DropSchema(name, cascade=True))
        admin.dispose()


@pytest.fixture
def migrated_database(isolated_database: Engine) -> Engine:
    with isolated_database.begin() as connection:
        command.upgrade(
            Config("alembic.ini", attributes={"connection": connection}), "head"
        )
    return isolated_database
