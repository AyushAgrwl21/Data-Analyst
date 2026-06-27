"""Integration tests for cleaning API endpoint."""

from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.mark.asyncio
async def test_clean_uploaded_dataset() -> None:
    csv_bytes = (FIXTURES_DIR / "mixed_dataset.csv").read_bytes()

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        upload_response = await client.post(
            "/api/upload",
            files={"file": ("mixed_dataset.csv", csv_bytes, "text/csv")},
        )
        assert upload_response.status_code == 201
        file_id = upload_response.json()["file_id"]

        clean_response = await client.post(f"/api/datasets/{file_id}/clean")

    assert clean_response.status_code == 200
    data = clean_response.json()

    assert data["dataset_id"] == file_id
    assert 0.0 <= data["quality_score"] <= 100.0
    assert data["summary"]["missing_values_after"] == 0
    assert data["summary"]["duplicates_removed"] >= 1
    assert Path(data["cleaned_file_path"]).exists()


@pytest.mark.asyncio
async def test_clean_unknown_dataset_returns_error() -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post("/api/datasets/non-existent-id/clean")

    assert response.status_code == 400
    assert response.json()["error"] == "Dataset not found"
