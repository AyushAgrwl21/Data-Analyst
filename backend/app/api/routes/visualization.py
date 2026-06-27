"""Visualization API routes."""

import logging
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.schemas.chart import VisualizationResponse
from app.services.visualization_service import VisualizationService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Visualization"])

_visualization_service = VisualizationService()
_settings = get_settings()


@router.post(
    "/datasets/{file_id}/visualizations",
    response_model=VisualizationResponse,
    summary="Generate Plotly visualizations",
)
async def generate_visualizations(
    file_id: str,
    session: AsyncSession = Depends(get_db),
) -> VisualizationResponse:
    """Generate charts as HTML files and return metadata."""
    logger.info("Visualization request for file_id=%s", file_id)
    return await _visualization_service.generate(session, file_id)


@router.get(
    "/datasets/{file_id}/charts/{chart_id}",
    summary="Serve a generated Plotly chart HTML file",
)
async def get_chart_html(file_id: str, chart_id: str) -> FileResponse:
    """Return the HTML file for an embedded chart iframe."""
    charts_dir = _settings.upload_dir / "charts" / file_id
    if not charts_dir.is_dir():
        raise HTTPException(status_code=404, detail="Charts not found for this dataset.")

    matches = list(charts_dir.glob(f"*_{chart_id}.html"))
    if not matches:
        raise HTTPException(status_code=404, detail=f"Chart '{chart_id}' not found.")

    return FileResponse(matches[0], media_type="text/html")