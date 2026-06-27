"""Tests for FastAPI application foundation."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.core.exceptions import DataAnalystError
from app.main import app


@pytest.mark.asyncio
async def test_health_check() -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/api/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "version" in data
    assert "environment" in data
    assert "X-Request-ID" in response.headers


@pytest.mark.asyncio
async def test_cors_headers() -> None:
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.options(
            "/api/health",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": "GET",
            },
        )

    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


@pytest.mark.asyncio
async def test_validation_error_handler() -> None:
    @app.get("/api/test/validation")
    async def validation_probe(value: int) -> dict[str, int]:
        return {"value": value}

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/api/test/validation", params={"value": "bad"})

    assert response.status_code == 422
    body = response.json()
    assert body["error"] == "Validation error"
    assert "detail" in body
    assert "request_id" in body

    app.router.routes = [
        route
        for route in app.router.routes
        if getattr(route, "path", None) != "/api/test/validation"
    ]


@pytest.mark.asyncio
async def test_domain_error_handler() -> None:
    @app.get("/api/test/domain-error")
    async def domain_error_probe() -> None:
        raise DataAnalystError("Test domain error", detail="Something went wrong")

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/api/test/domain-error")

    assert response.status_code == 400
    body = response.json()
    assert body["error"] == "Test domain error"
    assert body["detail"] == "Something went wrong"

    app.router.routes = [
        route
        for route in app.router.routes
        if getattr(route, "path", None) != "/api/test/domain-error"
    ]
