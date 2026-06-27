"""Shared pytest fixtures for backend tests."""

import pytest

from app.core.database import init_db


@pytest.fixture(autouse=True)
async def prepare_database() -> None:
    """Ensure SQLite tables exist before each test."""
    await init_db()
