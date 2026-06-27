"""Report generation API routes."""

import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.schemas.report import ReportResponse
from app.services.report_service import ReportService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Reports"])

_report_service = ReportService()
_settings = get_settings()


@router.post(
    "/datasets/{file_id}/reports",
    response_model=ReportResponse,
    summary="Generate PDF and HTML analysis report",
)
async def generate_report(
    file_id: str,
    use_gemini: bool = Query(default=False, description="Use Gemini for insight section"),
    session: AsyncSession = Depends(get_db),
) -> ReportResponse:
    """
    Generate a full analysis report with sections:
    Executive Summary, Dataset Overview, Data Quality, EDA Results,
    Visualizations, Insights, and Recommendations.
    """
    logger.info("Report request file_id=%s use_gemini=%s", file_id, use_gemini)
    return await _report_service.generate_report(
        session,
        file_id,
        use_gemini=use_gemini,
    )


@router.get(
    "/datasets/{file_id}/reports/download",
    summary="Download a generated report file",
)
async def download_report(
    file_id: str,
    format: str = Query(default="pdf", pattern="^(pdf|html)$"),
) -> FileResponse:
    """Download the HTML or PDF report for a dataset."""
    report_dir = _settings.reports_dir / file_id
    suffix = "pdf" if format == "pdf" else "html"
    report_path = report_dir / f"report_{file_id}.{suffix}"

    if not report_path.is_file():
        raise HTTPException(
            status_code=404,
            detail=f"Report not found. Generate a report first.",
        )

    media_type = "application/pdf" if format == "pdf" else "text/html"
    return FileResponse(
        report_path,
        media_type=media_type,
        filename=f"analysis_report_{file_id[:8]}.{suffix}",
    )
