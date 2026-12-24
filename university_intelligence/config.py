"""Typed runtime configuration for the application."""

from typing import Annotated

from pydantic import Field, PostgresDsn, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="UKHE_",
        env_file=".env",
        env_file_encoding="utf-8",
        hide_input_in_errors=True,
        extra="ignore",
    )

    database_url: PostgresDsn = Field(
        default=PostgresDsn("postgresql://ukhe:ukhe_local@127.0.0.1:5432/ukhe"),
        repr=False,
    )
    database_timeout_seconds: Annotated[int, Field(ge=2, le=10)] = 2

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, url: PostgresDsn) -> PostgresDsn:
        if url.scheme not in {"postgresql", "postgres"} or len(url.hosts()) != 1:
            raise ValueError("Use a PostgreSQL connection URL with a single host")
        return url
