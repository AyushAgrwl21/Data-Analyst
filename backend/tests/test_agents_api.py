"""Integration tests for EDA, visualization, and insight API endpoints."""

from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.mark.asyncio
async def test_eda_visualization_insight_pipeline() -> None:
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

        eda_response = await client.get(f"/api/datasets/{file_id}/eda")
        assert eda_response.status_code == 200
        eda_data = eda_response.json()
        assert eda_data["dataset_id"] == file_id
        assert "correlation_analysis" in eda_data

        viz_response = await client.post(f"/api/datasets/{file_id}/visualizations")
        assert viz_response.status_code == 200
        viz_data = viz_response.json()
        assert viz_data["chart_count"] >= 1
        assert Path(viz_data["charts"][0]["html_path"]).exists()

        insight_response = await client.post(
            f"/api/datasets/{file_id}/insights",
            params={"use_gemini": "false"},
        )
        assert insight_response.status_code == 200
        insight_data = insight_response.json()
        assert insight_data["dataset_id"] == file_id
        assert len(insight_data["recommendations"]) >= 1
