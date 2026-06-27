"""Integration tests for analysis API endpoint."""

from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.mark.asyncio
async def test_analyze_uploaded_dataset() -> None:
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

        analysis_response = await client.get(f"/api/datasets/{file_id}/analysis")

    assert analysis_response.status_code == 200
    data = analysis_response.json()

    assert data["dataset_id"] == file_id
    assert data["row_count"] == 5
    assert data["column_count"] == 6
    assert data["duplicate_row_count"] == 1
    assert "age" in data["summary"]["numerical_columns"]
    assert "city" in data["summary"]["categorical_columns"]
    assert "joined" in data["summary"]["datetime_columns"]
    assert "salary" in data["summary"]["columns_with_missing_values"]


@pytest.mark.asyncio
async def test_analyze_unknown_dataset_returns_error() -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/api/datasets/non-existent-id/analysis")

    assert response.status_code == 400
    assert response.json()["error"] == "Dataset not found"
