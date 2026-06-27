"""Insights API routes."""

import logging

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.insights import InsightResponse
from app.services.insight_service import InsightService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Insights"])

_insight_service = InsightService()


@router.post(
    "/datasets/{file_id}/insights",
    response_model=InsightResponse,
    summary="Generate AI insights",
)
async def generate_insights(
    file_id: str,
    use_gemini: bool = Query(default=True, description="Use Gemini API when key is configured"),
    session: AsyncSession = Depends(get_db),
) -> InsightResponse:
    """Generate key insights, trends, anomalies, and recommendations."""
    logger.info("Insight request for file_id=%s use_gemini=%s", file_id, use_gemini)
    return await _insight_service.generate(session, file_id, use_gemini=use_gemini)
