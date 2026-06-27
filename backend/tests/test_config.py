"""Tests for application configuration."""

import os
from pathlib import Path

import pytest

from app.core.config import Settings, get_settings


def test_settings_defaults() -> None:
    settings = Settings()
    assert settings.app_name == "Agentic Data Analyst"
    assert settings.database_url.startswith("sqlite:///")
    assert settings.async_database_url.startswith("sqlite+aiosqlite:///")


def test_settings_parse_comma_separated_origins(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(
        "ALLOWED_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    )
    settings = Settings()
    assert settings.allowed_origins == [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]


def test_settings_creates_directories(tmp_path: Path) -> None:
    upload_dir = tmp_path / "uploads"
    reports_dir = tmp_path / "reports"
    log_dir = tmp_path / "logs"

    settings = Settings(
        upload_dir=upload_dir,
        reports_dir=reports_dir,
        log_dir=log_dir,
    )
    settings.ensure_directories()

    assert upload_dir.exists()
    assert reports_dir.exists()
    assert log_dir.exists()


def test_get_settings_is_cached() -> None:
    get_settings.cache_clear()
    first = get_settings()
    second = get_settings()
    assert first is second
    get_settings.cache_clear()

    if "ALLOWED_ORIGINS" in os.environ:
        get_settings.cache_clear()
