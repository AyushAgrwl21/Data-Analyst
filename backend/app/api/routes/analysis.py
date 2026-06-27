"""Analysis API routes."""

import logging

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.analysis import DatasetAnalysisResponse
from app.services.analysis_service import AnalysisService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Analysis"])

_analysis_service = AnalysisService()


@router.get(
    "/datasets/{file_id}/analysis",
    response_model=DatasetAnalysisResponse,
    summary="Analyze an uploaded dataset",
)
async def analyze_dataset(
    file_id: str,
    session: AsyncSession = Depends(get_db),
) -> DatasetAnalysisResponse:
    """
    Analyze a dataset and return structured JSON metadata.

    Includes column names, dtypes, missing values, duplicates, and column groups.
    """
    logger.info("Analysis request for file_id=%s", file_id)
    return await _analysis_service.analyze_dataset(session, file_id)
