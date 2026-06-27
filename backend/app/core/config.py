"""
Application configuration using Pydantic Settings.

Loads all values from environment variables and the local `.env` file.
Single source of truth for runtime settings.
"""

from functools import lru_cache
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration object — all fields are validated at startup."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── App ──────────────────────────────────────────────────────────────
    app_name: str = Field(default="Agentic Data Analyst")
    app_version: str = Field(default="0.1.0")
    debug: bool = Field(default=False)
    environment: Literal["development", "staging", "production"] = Field(
        default="development"
    )

    # ── Server ───────────────────────────────────────────────────────────
    host: str = Field(default="127.0.0.1")
    port: int = Field(default=8000)

    # ── CORS ─────────────────────────────────────────────────────────────
    allowed_origins: Annotated[
        list[str],
        NoDecode,
        Field(default=["http://localhost:5173", "http://127.0.0.1:5173"]),
    ]

    # ── Google Gemini ─────────────────────────────────────────────────────
    gemini_api_key: str = Field(default="")
    gemini_model: str = Field(default="gemini-1.5-flash")

    # ── File Upload ───────────────────────────────────────────────────────
    upload_dir: Path = Field(default=Path("uploads"))
    max_upload_size_mb: int = Field(default=50)
    allowed_extensions: Annotated[
        list[str],
        NoDecode,
        Field(default=["csv", "xlsx"]),
    ]

    # ── Database (SQLite) ─────────────────────────────────────────────────
    database_url: str = Field(default="sqlite:///./data_analyst.db")

    # ── Reports ───────────────────────────────────────────────────────────
    reports_dir: Path = Field(default=Path("reports"))

    # ── Logging ───────────────────────────────────────────────────────────
    log_level: str = Field(default="INFO")
    log_dir: Path = Field(default=Path("logs"))
    log_format: Literal["text", "json"] = Field(default="text")

    @field_validator("allowed_origins", mode="before")
    @classmethod
    def parse_origins(cls, value: str | list[str]) -> list[str]:
        """Accept comma-separated string or a list."""
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("allowed_extensions", mode="before")
    @classmethod
    def parse_extensions(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [ext.strip().lower() for ext in value.split(",") if ext.strip()]
        return value

    @property
    def async_database_url(self) -> str:
        """Return the SQLAlchemy async URL for SQLite."""
        if self.database_url.startswith("sqlite:///"):
            return self.database_url.replace("sqlite:///", "sqlite+aiosqlite:///", 1)
        return self.database_url

    def ensure_directories(self) -> None:
        """Create required local directories if they do not exist."""
        for directory in (self.upload_dir, self.reports_dir, self.log_dir):
            directory.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return a cached Settings singleton — safe to call anywhere."""
    settings = Settings()
    settings.ensure_directories()
    return settings
