"""EDA API routes."""

import logging

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.eda import EDAResponse
from app.services.eda_service import EDAService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["EDA"])

_eda_service = EDAService()


@router.get(
    "/datasets/{file_id}/eda",
    response_model=EDAResponse,
    summary="Run exploratory data analysis",
)
async def run_eda(
    file_id: str,
    session: AsyncSession = Depends(get_db),
) -> EDAResponse:
    """Return structured EDA JSON for a dataset."""
    logger.info("EDA request for file_id=%s", file_id)
    return await _eda_service.analyze(session, file_id)
