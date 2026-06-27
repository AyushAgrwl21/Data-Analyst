"""Dataset analysis engine — pure pandas-based inspection logic."""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd
from pandas.api.types import is_bool_dtype, is_datetime64_any_dtype, is_numeric_dtype

from app.schemas.analysis import (
    AnalysisSummary,
    CategoricalColumnStats,
    CategoricalValueCount,
    ColumnAnalysis,
    ColumnType,
    DatasetAnalysisResponse,
    DatetimeColumnStats,
    NumericalColumnStats,
)

logger = logging.getLogger(__name__)

_DATETIME_PARSE_THRESHOLD = 0.8
_TOP_CATEGORICAL_VALUES = 5


class DatasetAnalyzer:
    """Analyzes a pandas DataFrame and returns structured analysis metadata."""

    def analyze(self, dataframe: pd.DataFrame, dataset_id: str) -> DatasetAnalysisResponse:
        """
        Run full dataset analysis and return a structured response model.

        Args:
            dataframe: Loaded dataset as a DataFrame.
            dataset_id: Identifier for the dataset (typically the upload file_id).

        Returns:
            DatasetAnalysisResponse ready for JSON serialization.
        """
        logger.info(
            "Analyzing dataset_id=%s shape=(%d, %d)",
            dataset_id,
            dataframe.shape[0],
            dataframe.shape[1],
        )

        row_count = int(dataframe.shape[0])
        column_count = int(dataframe.shape[1])
        duplicate_row_count = int(dataframe.duplicated().sum())
        memory_usage_bytes = int(dataframe.memory_usage(deep=True).sum())

        column_analyses = [
            self._analyze_column(dataframe, column_name)
            for column_name in dataframe.columns
        ]

        summary = self._build_summary(column_analyses)

        return DatasetAnalysisResponse(
            dataset_id=dataset_id,
            row_count=row_count,
            column_count=column_count,
            duplicate_row_count=duplicate_row_count,
            memory_usage_bytes=memory_usage_bytes,
            summary=summary,
            columns=column_analyses,
        )

    def _analyze_column(
        self,
        dataframe: pd.DataFrame,
        column_name: str,
    ) -> ColumnAnalysis:
        series = dataframe[column_name]
        null_count = int(series.isna().sum())
        non_null_count = int(series.notna().sum())
        null_percentage = round((null_count / len(series) * 100) if len(series) else 0.0, 2)
        unique_count = int(series.nunique(dropna=True))
        column_type = self._classify_column(series)

        numerical_stats: NumericalColumnStats | None = None
        categorical_stats: CategoricalColumnStats | None = None
        datetime_stats: DatetimeColumnStats | None = None

        if column_type == ColumnType.NUMERICAL:
            numerical_stats = self._numerical_stats(series)
        elif column_type == ColumnType.CATEGORICAL:
            categorical_stats = self._categorical_stats(series)
        elif column_type == ColumnType.DATETIME:
            datetime_stats = self._datetime_stats(series)

        return ColumnAnalysis(
            name=str(column_name),
            dtype=str(series.dtype),
            column_type=column_type,
            null_count=null_count,
            null_percentage=null_percentage,
            unique_count=unique_count if non_null_count > 0 else 0,
            numerical_stats=numerical_stats,
            categorical_stats=categorical_stats,
            datetime_stats=datetime_stats,
        )

    def _classify_column(self, series: pd.Series) -> ColumnType:
        if is_datetime64_any_dtype(series.dtype):
            return ColumnType.DATETIME

        if is_numeric_dtype(series.dtype) and not is_bool_dtype(series.dtype):
            return ColumnType.NUMERICAL

        if is_bool_dtype(series.dtype):
            return ColumnType.CATEGORICAL

        if self._is_datetime_like(series):
            return ColumnType.DATETIME

        return ColumnType.CATEGORICAL

    def _is_datetime_like(self, series: pd.Series) -> bool:
        non_null = series.dropna()
        if non_null.empty:
            return False

        parsed = pd.to_datetime(non_null, errors="coerce", utc=False)
        valid_ratio = parsed.notna().sum() / len(non_null)
        return valid_ratio >= _DATETIME_PARSE_THRESHOLD

    def _numerical_stats(self, series: pd.Series) -> NumericalColumnStats:
        numeric = pd.to_numeric(series, errors="coerce")
        return NumericalColumnStats(
            min=_to_float(numeric.min()),
            max=_to_float(numeric.max()),
            mean=_to_float(numeric.mean()),
            median=_to_float(numeric.median()),
            std=_to_float(numeric.std()),
        )

    def _categorical_stats(self, series: pd.Series) -> CategoricalColumnStats:
        value_counts = series.astype("string").value_counts(dropna=True).head(
            _TOP_CATEGORICAL_VALUES
        )
        top_values = [
            CategoricalValueCount(value=str(value), count=int(count))
            for value, count in value_counts.items()
        ]
        return CategoricalColumnStats(top_values=top_values)

    def _datetime_stats(self, series: pd.Series) -> DatetimeColumnStats:
        datetime_series = pd.to_datetime(series, errors="coerce", utc=False)
        valid = datetime_series.dropna()
        if valid.empty:
            return DatetimeColumnStats()

        return DatetimeColumnStats(
            min=_format_timestamp(valid.min()),
            max=_format_timestamp(valid.max()),
        )

    def _build_summary(self, columns: list[ColumnAnalysis]) -> AnalysisSummary:
        column_names = [column.name for column in columns]
        numerical_columns = [
            column.name for column in columns if column.column_type == ColumnType.NUMERICAL
        ]
        categorical_columns = [
            column.name for column in columns if column.column_type == ColumnType.CATEGORICAL
        ]
        datetime_columns = [
            column.name for column in columns if column.column_type == ColumnType.DATETIME
        ]
        columns_with_missing = [
            column.name for column in columns if column.null_count > 0
        ]
        total_missing_values = sum(column.null_count for column in columns)

        return AnalysisSummary(
            column_names=column_names,
            numerical_columns=numerical_columns,
            categorical_columns=categorical_columns,
            datetime_columns=datetime_columns,
            total_missing_values=total_missing_values,
            columns_with_missing_values=columns_with_missing,
        )


def _to_float(value: Any) -> float | None:
    if value is None or pd.isna(value):
        return None
    return round(float(value), 4)


def _format_timestamp(value: Any) -> str | None:
    if value is None or pd.isna(value):
        return None
    timestamp = pd.Timestamp(value)
    return timestamp.isoformat()
