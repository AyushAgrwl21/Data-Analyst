"""Integration tests for LangGraph pipeline API."""

from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.mark.asyncio
async def test_pipeline_workflow_endpoint() -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/api/pipeline/workflow")

    assert response.status_code == 200
    data = response.json()
    assert data["nodes"][0] == "analyzer"
    assert data["nodes"][-1] == "insight"


@pytest.mark.asyncio
async def test_run_full_pipeline_endpoint() -> None:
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

        pipeline_response = await client.post(
            f"/api/datasets/{file_id}/pipeline",
            params={"use_gemini": "false", "max_retries": "1"},
        )

    assert pipeline_response.status_code == 200
    data = pipeline_response.json()
    assert data["dataset_id"] == file_id
    assert data["status"] == "completed"
    assert data["analysis_result"] is not None
    assert data["cleaning_result"] is not None
    assert data["eda_result"] is not None
    assert data["visualization_result"] is not None
    assert data["insight_result"] is not None
    assert len(data["execution_log"]) >= 5
