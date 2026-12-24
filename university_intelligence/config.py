"""Typed runtime configuration for the application."""

from typing import Annotated

from pydantic import Field, PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="UKHE_",
        env_file=".env",
        env_file_encoding="utf-8",
        hide_input_in_errors=True,
    )

    database_url: PostgresDsn = PostgresDsn(
        "postgresql://ukhe:ukhe_local@127.0.0.1:5432/ukhe"
    )
    database_timeout_seconds: Annotated[int, Field(ge=2, le=10)] = 2
