"""Integration tests for report generation API."""

from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.mark.asyncio
async def test_generate_report_endpoint() -> None:
    csv_bytes = (FIXTURES_DIR / "mixed_dataset.csv").read_bytes()

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        upload = await client.post(
            "/api/upload",
            files={"file": ("mixed_dataset.csv", csv_bytes, "text/csv")},
        )
        assert upload.status_code == 201
        file_id = upload.json()["file_id"]

        response = await client.post(
            f"/api/datasets/{file_id}/reports",
            params={"use_gemini": "false"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["dataset_id"] == file_id
    assert Path(data["html_path"]).exists()
    assert Path(data["pdf_path"]).exists()
    assert data["file_size_bytes_html"] > 0
    assert data["file_size_bytes_pdf"] > 0

    html = Path(data["html_path"]).read_text(encoding="utf-8")
    assert "Executive Summary" in html
    assert "Recommendations" in html
