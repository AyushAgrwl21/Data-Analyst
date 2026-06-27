"""Integration tests for Chat With Data API."""

from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.mark.asyncio
async def test_chat_api_highest_sales() -> None:
    csv_bytes = (FIXTURES_DIR / "sales_dataset.csv").read_bytes()

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        upload = await client.post(
            "/api/upload",
            files={"file": ("sales_dataset.csv", csv_bytes, "text/csv")},
        )
        assert upload.status_code == 201
        file_id = upload.json()["file_id"]

        response = await client.post(
            f"/api/datasets/{file_id}/chat",
            json={"question": "Which region has highest sales?"},
            params={"use_gemini": "false"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["dataset_id"] == file_id
    assert data["operation"] == "groupby_max"
    assert "East" in data["answer"]
    assert len(data["data"]) >= 1


@pytest.mark.asyncio
async def test_chat_api_monthly_revenue() -> None:
    csv_bytes = (FIXTURES_DIR / "sales_dataset.csv").read_bytes()

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        upload = await client.post(
            "/api/upload",
            files={"file": ("sales_dataset.csv", csv_bytes, "text/csv")},
        )
        file_id = upload.json()["file_id"]

        response = await client.post(
            f"/api/datasets/{file_id}/chat",
            json={"question": "Show monthly revenue."},
            params={"use_gemini": "false"},
        )

    assert response.status_code == 200
    assert response.json()["operation"] == "time_series_sum"
