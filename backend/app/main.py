"""
FastAPI application entry point.

Responsibilities:
- Creates the FastAPI app instance
- Registers middleware (CORS, request logging, error handling)
- Attaches routers (added progressively per module)
- Handles startup / shutdown lifecycle events
"""

import logging
import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from app.api.routes.analysis import router as analysis_router
from app.api.routes.cleaning import router as cleaning_router
from app.api.routes.eda import router as eda_router
from app.api.routes.insights import router as insights_router
from app.api.routes.chat import router as chat_router
from app.api.routes.pipeline import router as pipeline_router
from app.api.routes.reports import router as reports_router
from app.api.routes.upload import router as upload_router
from app.api.routes.visualization import router as visualization_router
from app.core.config import get_settings
from app.core.database import close_db, init_db
from app.core.exceptions import DataAnalystError
from app.core.logging import setup_logging

setup_logging()
logger = logging.getLogger(__name__)
settings = get_settings()


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log every HTTP request with duration and attach a request ID."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.state.request_id = request_id
        start = time.perf_counter()

        logger.info(
            "Request started",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
            },
        )

        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)

        logger.info(
            "Request completed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )

        response.headers["X-Request-ID"] = request_id
        return response


class ErrorHandlingMiddleware(BaseHTTPMiddleware):
    """Catch unhandled exceptions and return a safe JSON error response."""

    async def dispatch(
        self, request: Request, call_next: RequestResponseEndpoint
    ) -> Response:
        try:
            return await call_next(request)
        except Exception as exc:
            request_id = getattr(request.state, "request_id", "unknown")
            logger.exception(
                "Unhandled exception",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "path": request.url.path,
                },
            )
            content: dict[str, Any] = {
                "error": "Internal server error",
                "detail": "An unexpected error occurred.",
                "request_id": request_id,
            }
            if settings.debug:
                content["detail"] = str(exc)
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content=content,
            )


def _error_payload(
    *,
    error: str,
    detail: str,
    request: Request | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {"error": error, "detail": detail}
    if request is not None:
        payload["request_id"] = getattr(request.state, "request_id", None)
    return payload


def register_exception_handlers(app: FastAPI) -> None:
    """Register global exception handlers for consistent API error responses."""

    @app.exception_handler(DataAnalystError)
    async def domain_exception_handler(
        request: Request, exc: DataAnalystError
    ) -> JSONResponse:
        logger.error(
            "Domain error: %s | detail: %s",
            exc.message,
            exc.detail,
            extra={"request_id": getattr(request.state, "request_id", None)},
        )
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content=_error_payload(
                error=exc.message,
                detail=exc.detail,
                request=request,
            ),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        logger.warning(
            "Validation error on %s %s",
            request.method,
            request.url.path,
            extra={"request_id": getattr(request.state, "request_id", None)},
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=_error_payload(
                error="Validation error",
                detail=str(exc.errors()),
                request=request,
            ),
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        detail = exc.detail if isinstance(exc.detail, str) else str(exc.detail)
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(error="HTTP error", detail=detail, request=request),
        )


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Application lifespan — startup and shutdown hooks."""
    logger.info("Starting %s v%s", settings.app_name, settings.app_version)
    await init_db()
    logger.info("Application startup complete.")
    yield
    await close_db()
    logger.info("Application shutting down.")


def create_application() -> FastAPI:
    """Application factory — returns a fully configured FastAPI instance."""
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Agentic Autonomous Data Analyst — REST API",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
        debug=settings.debug,
        lifespan=lifespan,
    )

    app.add_middleware(ErrorHandlingMiddleware)
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )

    register_exception_handlers(app)

    app.include_router(upload_router, prefix="/api")
    app.include_router(analysis_router, prefix="/api")
    app.include_router(cleaning_router, prefix="/api")
    app.include_router(eda_router, prefix="/api")
    app.include_router(visualization_router, prefix="/api")
    app.include_router(insights_router, prefix="/api")
    app.include_router(pipeline_router, prefix="/api")
    app.include_router(chat_router, prefix="/api")
    app.include_router(reports_router, prefix="/api")

    @app.get("/api/health", tags=["System"])
    async def health_check() -> dict[str, str]:
        """Lightweight liveness probe — used by the frontend to check connectivity."""
        return {
            "status": "ok",
            "version": settings.app_version,
            "environment": settings.environment,
        }

    return app


app = create_application()
