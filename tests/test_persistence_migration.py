from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, inspect

from university_intelligence.persistence.schema import metadata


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
