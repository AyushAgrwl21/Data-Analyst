"""Dataset CRUD service."""

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.dataset import Dataset
from app.services.file_service import SavedFile

logger = logging.getLogger(__name__)


class DatasetService:
    """Persists dataset metadata after a successful upload."""

    async def create_from_upload(
        self,
        session: AsyncSession,
        saved_file: SavedFile,
    ) -> Dataset:
        """Create a dataset record from a saved upload."""
        dataset = Dataset(
            id=saved_file.file_id,
            filename=saved_file.stored_filename,
            original_filename=saved_file.original_filename,
            file_path=str(saved_file.file_path),
            file_size=saved_file.file_size,
            row_count=saved_file.row_count,
            column_count=saved_file.column_count,
            status="uploaded",
        )
        session.add(dataset)
        await session.flush()
        await session.refresh(dataset)

        logger.info(
            "Created dataset record file_id=%s rows=%d cols=%d",
            dataset.id,
            dataset.row_count,
            dataset.column_count,
        )
        return dataset
