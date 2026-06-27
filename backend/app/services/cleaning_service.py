"""Data cleaning service — orchestrates loading, cleaning, and persistence."""

import asyncio
import logging
from pathlib import Path

import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.cleaning_agent import DataCleaningAgent
from app.core.config import get_settings
from app.core.exceptions import DatasetNotFoundError
from app.models.dataset import Dataset
from app.schemas.cleaning import CleaningResult
from app.utils.data_utils import load_dataframe
from app.utils.file_utils import get_file_extension

logger = logging.getLogger(__name__)


class CleaningService:
    """Loads datasets and runs the data cleaning agent."""

    def __init__(self) -> None:
        self._agent = DataCleaningAgent()
        self._settings = get_settings()

    @property
    def cleaned_dir(self) -> Path:
        return self._settings.upload_dir / "cleaned"

    async def clean_dataset(
        self,
        session: AsyncSession,
        dataset_id: str,
    ) -> CleaningResult:
        """
        Load a dataset by ID, clean it, save the result, and return a summary.

        Raises:
            DatasetNotFoundError: If the dataset ID does not exist.
        """
        dataset = await session.get(Dataset, dataset_id)
        if dataset is None:
            raise DatasetNotFoundError(
                "Dataset not found",
                detail=f"No dataset exists with id '{dataset_id}'.",
            )

        file_path = Path(dataset.file_path)
        extension = get_file_extension(dataset.original_filename)

        logger.info("Cleaning dataset_id=%s from path=%s", dataset_id, file_path)
        dataframe = await asyncio.to_thread(load_dataframe, file_path, extension)

        _, result = await asyncio.to_thread(
            self._agent.clean_and_save,
            dataframe,
            dataset_id,
            self.cleaned_dir,
        )

        dataset.status = "cleaned"
        dataset.row_count = result.summary.cleaned_row_count
        await session.flush()

        return result

    def clean_dataframe(
        self,
        dataframe: pd.DataFrame,
        dataset_id: str,
    ) -> tuple[pd.DataFrame, CleaningResult]:
        """Clean an in-memory DataFrame — useful for tests and agents."""
        return self._agent.clean(dataframe, dataset_id)

    def clean_and_save_dataframe(
        self,
        dataframe: pd.DataFrame,
        dataset_id: str,
    ) -> tuple[pd.DataFrame, CleaningResult]:
        """Clean an in-memory DataFrame and persist the cleaned CSV."""
        return self._agent.clean_and_save(dataframe, dataset_id, self.cleaned_dir)
