"""Cleaning API routes."""

import logging

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.cleaning import CleaningResult
from app.services.cleaning_service import CleaningService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Cleaning"])

_cleaning_service = CleaningService()


@router.post(
    "/datasets/{file_id}/clean",
    response_model=CleaningResult,
    summary="Clean an uploaded dataset",
)
async def clean_dataset(
    file_id: str,
    session: AsyncSession = Depends(get_db),
) -> CleaningResult:
    """
    Run the data cleaning agent on a dataset.

    Handles missing values, duplicates, incorrect types, and outliers.
    Returns a cleaning summary and quality score.
    """
    logger.info("Cleaning request for file_id=%s", file_id)
    return await _cleaning_service.clean_dataset(session, file_id)
