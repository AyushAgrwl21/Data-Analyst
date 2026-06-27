"""Upload API routes."""

import logging

from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.dataset import UploadResponse
from app.services.dataset_service import DatasetService
from app.services.file_service import FileService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Upload"])

_file_service = FileService()
_dataset_service = DatasetService()


@router.post(
    "/upload",
    response_model=UploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a CSV or XLSX dataset",
)
async def upload_dataset(
    file: UploadFile = File(..., description="CSV or XLSX file to upload"),
    session: AsyncSession = Depends(get_db),
) -> UploadResponse:
    """
    Accept a dataset file, validate it, store it on disk, and return metadata.

    Accepted formats: CSV, XLSX.
    """
    logger.info("Upload request received: filename=%s", file.filename)

    saved_file = await _file_service.save_upload(file)
    await _dataset_service.create_from_upload(session, saved_file)

    return UploadResponse(
        file_id=saved_file.file_id,
        filename=saved_file.original_filename,
        row_count=saved_file.row_count,
        column_count=saved_file.column_count,
    )
