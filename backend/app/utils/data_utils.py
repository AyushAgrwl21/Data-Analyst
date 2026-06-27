"""DataFrame and data utilities."""

import logging
from pathlib import Path

import pandas as pd

from app.core.exceptions import DataProcessingError, DataValidationError

logger = logging.getLogger(__name__)


def read_dataset_shape(file_path: Path, extension: str) -> tuple[int, int]:
    """
    Read a CSV or XLSX file and return ``(row_count, column_count)``.

    Raises:
        DataValidationError: If the file is empty.
        DataProcessingError: If pandas cannot parse the file.
    """
    dataframe = load_dataframe(file_path, extension)
    row_count = int(dataframe.shape[0])
    column_count = int(dataframe.shape[1])
    return row_count, column_count


def load_dataframe(file_path: Path, extension: str) -> pd.DataFrame:
    """
    Load a CSV or XLSX file into a pandas DataFrame.

    Raises:
        DataValidationError: If the file is empty.
        DataProcessingError: If pandas cannot parse the file.
    """
    try:
        if extension == "csv":
            dataframe = pd.read_csv(file_path)
        elif extension == "xlsx":
            dataframe = pd.read_excel(file_path, engine="openpyxl")
        else:
            raise DataProcessingError(
                "Unsupported file format",
                detail=f"Cannot load files with extension .{extension}",
            )
    except (DataProcessingError, DataValidationError):
        raise
    except Exception as exc:
        logger.exception("Failed to read dataset file: %s", file_path)
        raise DataProcessingError(
            "Failed to read dataset",
            detail=f"Could not parse the uploaded file: {exc}",
        ) from exc

    row_count = int(dataframe.shape[0])
    column_count = int(dataframe.shape[1])

    if row_count == 0 and column_count == 0:
        raise DataValidationError(
            "Empty dataset",
            detail="The uploaded file contains no readable data.",
        )

    return dataframe
