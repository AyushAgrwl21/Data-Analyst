"""Tests for file upload endpoint and validation."""

from io import BytesIO
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from openpyxl import Workbook

from app.main import app

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def sample_csv_bytes() -> bytes:
    return (FIXTURES_DIR / "sample.csv").read_bytes()


@pytest.fixture
def sample_xlsx_bytes() -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Data"
    sheet.append(["product", "price"])
    sheet.append(["Widget", 9.99])
    sheet.append(["Gadget", 14.50])

    buffer = BytesIO()
    workbook.save(buffer)
    return buffer.getvalue()


@pytest.mark.asyncio
async def test_upload_csv_success(sample_csv_bytes: bytes) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/api/upload",
            files={"file": ("sales.csv", sample_csv_bytes, "text/csv")},
        )

    assert response.status_code == 201
    data = response.json()
    assert data["filename"] == "sales.csv"
    assert data["row_count"] == 3
    assert data["column_count"] == 3
    assert len(data["file_id"]) == 36


@pytest.mark.asyncio
async def test_upload_xlsx_success(sample_xlsx_bytes: bytes) -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/api/upload",
            files={
                "file": (
                    "inventory.xlsx",
                    sample_xlsx_bytes,
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            },
        )

    assert response.status_code == 201
    data = response.json()
    assert data["filename"] == "inventory.xlsx"
    assert data["row_count"] == 2
    assert data["column_count"] == 2


@pytest.mark.asyncio
async def test_upload_rejects_unsupported_type() -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/api/upload",
            files={"file": ("notes.txt", b"hello", "text/plain")},
        )

    assert response.status_code == 400
    body = response.json()
    assert body["error"] == "Unsupported file type"


@pytest.mark.asyncio
async def test_upload_rejects_empty_file() -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.post(
            "/api/upload",
            files={"file": ("empty.csv", b"", "text/csv")},
        )

    assert response.status_code == 400
    body = response.json()
    assert body["error"] == "Empty file"
