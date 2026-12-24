from pathlib import Path

import pytest
from pydantic import ValidationError

from university_intelligence.config import Settings


def test_settings_reads_environment(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("UKHE_DATABASE_URL", "postgresql://example@localhost/example")
    monkeypatch.setenv("UKHE_DATABASE_TIMEOUT_SECONDS", "4")

    settings = Settings()

    assert settings.database_url.path == "/example"
    assert settings.database_timeout_seconds == 4


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("UKHE_DATABASE_URL", "sqlite:///example"),
        ("UKHE_DATABASE_TIMEOUT_SECONDS", "0"),
    ],
)
def test_invalid_settings_fail_early(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, key: str, value: str
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv(key, value)

    with pytest.raises(ValidationError):
        Settings()
