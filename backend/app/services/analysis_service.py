"""Statistical analysis service."""

import asyncio
import logging
from pathlib import Path

import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import DatasetNotFoundError
from app.models.dataset import Dataset
from app.schemas.analysis import DatasetAnalysisResponse
from app.services.analyzer import DatasetAnalyzer
from app.utils.data_utils import load_dataframe
from app.utils.file_utils import get_file_extension

logger = logging.getLogger(__name__)


class AnalysisService:
    """Loads datasets from disk and runs the analyzer."""

    def __init__(self) -> None:
        self._analyzer = DatasetAnalyzer()

    async def analyze_dataset(
        self,
        session: AsyncSession,
        dataset_id: str,
    ) -> DatasetAnalysisResponse:
        """
        Load a dataset by ID and return structured analysis JSON.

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

        logger.info("Running analysis for dataset_id=%s path=%s", dataset_id, file_path)
        dataframe = await asyncio.to_thread(load_dataframe, file_path, extension)
        result = self._analyzer.analyze(dataframe, dataset_id)

        dataset.status = "analysed"
        dataset.row_count = result.row_count
        dataset.column_count = result.column_count
        await session.flush()

        return result

    def analyze_dataframe(
        self,
        dataframe: pd.DataFrame,
        dataset_id: str,
    ) -> DatasetAnalysisResponse:
        """Analyze an in-memory DataFrame — useful for tests and agents."""
        return self._analyzer.analyze(dataframe, dataset_id)
