from collections.abc import Iterator
from os import environ
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, create_engine, inspect
from sqlalchemy.schema import CreateSchema, DropSchema

from university_intelligence.config import Settings
from university_intelligence.persistence.db import database_url, make_engine
from university_intelligence.persistence.schema import metadata

pytestmark = pytest.mark.skipif(
    environ.get("UKHE_TEST_POSTGRES") != "1",
    reason="requires the local PostgreSQL service",
)


@pytest.fixture
def isolated_database() -> Iterator[Engine]:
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


def migrate(engine: Engine, *, downgrade: bool = False) -> None:
    with engine.begin() as connection:
        config = Config("alembic.ini", attributes={"connection": connection})
        if downgrade:
            command.downgrade(config, "base")
        else:
            command.upgrade(config, "head")
            command.check(config)


def test_initial_migration_round_trip(isolated_database: Engine) -> None:
    migrate(isolated_database)
    assert set(inspect(isolated_database).get_table_names()) == {
        "alembic_version",
        *metadata.tables,
    }
    migrate(isolated_database, downgrade=True)
    assert inspect(isolated_database).get_table_names() == ["alembic_version"]
    migrate(isolated_database)
