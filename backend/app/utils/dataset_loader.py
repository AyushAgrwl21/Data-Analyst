"""Shared helpers for loading dataset files from disk."""

from pathlib import Path

import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import DatasetNotFoundError
from app.models.dataset import Dataset
from app.utils.data_utils import load_dataframe
from app.utils.file_utils import get_file_extension


async def get_dataset_or_raise(session: AsyncSession, dataset_id: str) -> Dataset:
    """Fetch a dataset by ID or raise DatasetNotFoundError."""
    dataset = await session.get(Dataset, dataset_id)
    if dataset is None:
        raise DatasetNotFoundError(
            "Dataset not found",
            detail=f"No dataset exists with id '{dataset_id}'.",
        )
    return dataset


def resolve_dataset_file_path(dataset: Dataset) -> Path:
    """Prefer cleaned CSV when available, otherwise use the original upload."""
    settings = get_settings()
    cleaned_path = settings.upload_dir / "cleaned" / f"cleaned_{dataset.id}.csv"
    if cleaned_path.exists():
        return cleaned_path
    return Path(dataset.file_path)


def load_dataset_dataframe(dataset: Dataset) -> pd.DataFrame:
    """Load the best available dataset file into a DataFrame."""
    file_path = resolve_dataset_file_path(dataset)
    if file_path.suffix.lower() == ".csv":
        extension = "csv"
    elif file_path.suffix.lower() == ".xlsx":
        extension = "xlsx"
    else:
        extension = get_file_extension(dataset.original_filename)
    return load_dataframe(file_path, extension)
