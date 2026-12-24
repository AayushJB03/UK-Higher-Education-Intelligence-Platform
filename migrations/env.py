"""Use the same typed PostgreSQL settings as the application."""

from alembic import context
from sqlalchemy.engine import Connection

from university_intelligence.config import Settings
from university_intelligence.persistence.db import database_url, make_engine
from university_intelligence.persistence.schema import metadata


def migrate(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=metadata)
    with context.begin_transaction():
        context.run_migrations()


if context.is_offline_mode():
    context.configure(
        dialect_name=database_url(Settings()).get_backend_name(),
        target_metadata=metadata,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()
else:
    existing = context.config.attributes.get("connection")
    if existing is not None:
        migrate(existing)
    else:
        engine = make_engine(Settings())
        try:
            with engine.connect() as connection:
                migrate(connection)
        finally:
            engine.dispose()
