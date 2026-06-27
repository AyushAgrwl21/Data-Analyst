"""
Exploratory Data Analysis agent — produces structured JSON only.

Covers descriptive statistics, correlations, distributions, categories, and trends.
"""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd
from pandas.api.types import is_datetime64_any_dtype, is_numeric_dtype

from app.schemas.eda import (
    CategoricalDescriptiveStats,
    CategorySummaries,
    CategorySummary,
    CorrelationAnalysis,
    CorrelationPair,
    DatetimeDescriptiveStats,
    DescriptiveStatistics,
    DistributionAnalysis,
    DistributionSummary,
    EDAResponse,
    NumericalDescriptiveStats,
    TrendPoint,
    TrendSummaries,
    TrendSummary,
)

logger = logging.getLogger(__name__)

_STRONG_CORRELATION_THRESHOLD = 0.7
_DATETIME_PARSE_THRESHOLD = 0.8
_TOP_CATEGORIES = 10


class EDAAgent:
    """Runs exploratory data analysis and returns JSON-serializable results."""

    def analyze(self, dataframe: pd.DataFrame, dataset_id: str) -> EDAResponse:
        """Execute full EDA pipeline on a DataFrame."""
        logger.info(
            "Running EDA dataset_id=%s shape=(%d, %d)",
            dataset_id,
            dataframe.shape[0],
            dataframe.shape[1],
        )

        working = self._prepare_dataframe(dataframe)
        numerical_columns = self._numerical_columns(working)
        categorical_columns = self._categorical_columns(working)
        datetime_columns = self._datetime_columns(working)

        return EDAResponse(
            dataset_id=dataset_id,
            row_count=int(working.shape[0]),
            column_count=int(working.shape[1]),
            descriptive_statistics=self._descriptive_statistics(
                working,
                numerical_columns,
                categorical_columns,
                datetime_columns,
            ),
            correlation_analysis=self._correlation_analysis(working, numerical_columns),
            distribution_analysis=self._distribution_analysis(working, numerical_columns),
            category_summaries=self._category_summaries(working, categorical_columns),
            trend_summaries=self._trend_summaries(working, datetime_columns),
        )

    def _prepare_dataframe(self, dataframe: pd.DataFrame) -> pd.DataFrame:
        prepared = dataframe.copy()
        for column in prepared.columns:
            series = prepared[column]
            if is_numeric_dtype(series.dtype) or is_datetime64_any_dtype(series.dtype):
                continue
            if self._is_mostly_numeric(series):
                prepared[column] = pd.to_numeric(series, errors="coerce")
            elif self._is_mostly_datetime(series):
                prepared[column] = pd.to_datetime(series, errors="coerce", utc=False)
        return prepared

    def _numerical_columns(self, dataframe: pd.DataFrame) -> list[str]:
        return [
            str(column)
            for column in dataframe.columns
            if is_numeric_dtype(dataframe[column].dtype)
        ]

    def _categorical_columns(self, dataframe: pd.DataFrame) -> list[str]:
        return [
            str(column)
            for column in dataframe.columns
            if column not in self._numerical_columns(dataframe)
            and not is_datetime64_any_dtype(dataframe[column].dtype)
        ]

    def _datetime_columns(self, dataframe: pd.DataFrame) -> list[str]:
        return [
            str(column)
            for column in dataframe.columns
            if is_datetime64_any_dtype(dataframe[column].dtype)
        ]

    def _descriptive_statistics(
        self,
        dataframe: pd.DataFrame,
        numerical_columns: list[str],
        categorical_columns: list[str],
        datetime_columns: list[str],
    ) -> DescriptiveStatistics:
        numerical_stats: list[NumericalDescriptiveStats] = []
        for column in numerical_columns:
            series = dataframe[column].dropna()
            if series.empty:
                continue
            described = series.describe()
            numerical_stats.append(
                NumericalDescriptiveStats(
                    column=column,
                    count=int(described.get("count", 0)),
                    mean=_to_float(described.get("mean")),
                    std=_to_float(described.get("std")),
                    min=_to_float(described.get("min")),
                    q1=_to_float(described.get("25%")),
                    median=_to_float(described.get("50%")),
                    q3=_to_float(described.get("75%")),
                    max=_to_float(described.get("max")),
                )
            )

        categorical_stats: list[CategoricalDescriptiveStats] = []
        for column in categorical_columns:
            series = dataframe[column]
            counts = series.value_counts(dropna=True)
            top_value = str(counts.index[0]) if not counts.empty else None
            categorical_stats.append(
                CategoricalDescriptiveStats(
                    column=column,
                    count=int(series.notna().sum()),
                    unique=int(series.nunique(dropna=True)),
                    top_value=top_value,
                    top_frequency=int(counts.iloc[0]) if not counts.empty else None,
                    null_count=int(series.isna().sum()),
                )
            )

        datetime_stats: list[DatetimeDescriptiveStats] = []
        for column in datetime_columns:
            series = pd.to_datetime(dataframe[column], errors="coerce")
            valid = series.dropna()
            datetime_stats.append(
                DatetimeDescriptiveStats(
                    column=column,
                    count=int(valid.count()),
                    min=_format_timestamp(valid.min()) if not valid.empty else None,
                    max=_format_timestamp(valid.max()) if not valid.empty else None,
                    null_count=int(series.isna().sum()),
                )
            )

        return DescriptiveStatistics(
            numerical=numerical_stats,
            categorical=categorical_stats,
            datetime=datetime_stats,
        )

    def _correlation_analysis(
        self,
        dataframe: pd.DataFrame,
        numerical_columns: list[str],
    ) -> CorrelationAnalysis:
        if len(numerical_columns) < 2:
            return CorrelationAnalysis(pairs=[], strong_correlations=[])

        correlation_matrix = dataframe[numerical_columns].corr(method="pearson")
        pairs: list[CorrelationPair] = []
        strong: list[CorrelationPair] = []

        for index, column_a in enumerate(numerical_columns):
            for column_b in numerical_columns[index + 1 :]:
                value = correlation_matrix.loc[column_a, column_b]
                if pd.isna(value):
                    continue
                pair = CorrelationPair(
                    column_a=column_a,
                    column_b=column_b,
                    correlation=round(float(value), 4),
                )
                pairs.append(pair)
                if abs(pair.correlation) >= _STRONG_CORRELATION_THRESHOLD:
                    strong.append(pair)

        return CorrelationAnalysis(pairs=pairs, strong_correlations=strong)

    def _distribution_analysis(
        self,
        dataframe: pd.DataFrame,
        numerical_columns: list[str],
    ) -> DistributionAnalysis:
        summaries: list[DistributionSummary] = []
        for column in numerical_columns:
            series = dataframe[column].dropna()
            if series.empty:
                continue
            skewness = _to_float(series.skew())
            kurtosis = _to_float(series.kurtosis())
            summaries.append(
                DistributionSummary(
                    column=column,
                    skewness=skewness,
                    kurtosis=kurtosis,
                    distribution_hint=_distribution_hint(skewness),
                )
            )
        return DistributionAnalysis(columns=summaries)

    def _category_summaries(
        self,
        dataframe: pd.DataFrame,
        categorical_columns: list[str],
    ) -> CategorySummaries:
        summaries: list[CategorySummary] = []
        for column in categorical_columns:
            series = dataframe[column].astype("string")
            counts = series.value_counts(dropna=True).head(_TOP_CATEGORIES)
            top_categories = [
                {"value": str(value), "count": int(count)}
                for value, count in counts.items()
            ]
            summaries.append(
                CategorySummary(
                    column=column,
                    unique_count=int(series.nunique(dropna=True)),
                    null_count=int(series.isna().sum()),
                    top_categories=top_categories,
                )
            )
        return CategorySummaries(columns=summaries)

    def _trend_summaries(
        self,
        dataframe: pd.DataFrame,
        datetime_columns: list[str],
    ) -> TrendSummaries:
        summaries: list[TrendSummary] = []
        for column in datetime_columns:
            series = pd.to_datetime(dataframe[column], errors="coerce").dropna()
            if series.empty:
                continue

            trend_frame = pd.DataFrame({"timestamp": series})
            trend_frame["period"] = trend_frame["timestamp"].dt.to_period("M").astype(str)
            grouped = trend_frame.groupby("period").size().reset_index(name="count")

            points = [
                TrendPoint(period=str(row["period"]), value=float(row["count"]))
                for _, row in grouped.iterrows()
            ]

            direction, slope = _trend_direction([point.value for point in points])
            summaries.append(
                TrendSummary(
                    column=column,
                    granularity="monthly",
                    direction=direction,
                    slope=slope,
                    points=points,
                )
            )

        return TrendSummaries(columns=summaries)

    def _is_mostly_numeric(self, series: pd.Series) -> bool:
        if is_numeric_dtype(series.dtype):
            return False
        non_null = series.dropna().astype(str)
        if non_null.empty:
            return False
        converted = pd.to_numeric(non_null, errors="coerce")
        return converted.notna().sum() / len(non_null) >= _DATETIME_PARSE_THRESHOLD

    def _is_mostly_datetime(self, series: pd.Series) -> bool:
        if is_datetime64_any_dtype(series.dtype) or is_numeric_dtype(series.dtype):
            return False
        non_null = series.dropna()
        if non_null.empty:
            return False
        as_text = non_null.astype(str)
        if not as_text.str.contains(r"[-/]", regex=True).any():
            return False
        parsed = pd.to_datetime(non_null, errors="coerce", utc=False)
        return parsed.notna().sum() / len(non_null) >= _DATETIME_PARSE_THRESHOLD


def _to_float(value: Any) -> float | None:
    if value is None or pd.isna(value):
        return None
    return round(float(value), 4)


def _format_timestamp(value: Any) -> str | None:
    if value is None or pd.isna(value):
        return None
    return pd.Timestamp(value).isoformat()


def _distribution_hint(skewness: float | None) -> str:
    if skewness is None:
        return "unknown"
    if abs(skewness) < 0.5:
        return "approximately symmetric"
    if skewness > 0:
        return "right-skewed"
    return "left-skewed"


def _trend_direction(values: list[float]) -> tuple[str, float | None]:
    if len(values) < 2:
        return "stable", None

    x_values = np.arange(len(values), dtype=float)
    slope = float(np.polyfit(x_values, np.array(values, dtype=float), 1)[0])

    if slope > 0.05:
        return "increasing", round(slope, 4)
    if slope < -0.05:
        return "decreasing", round(slope, 4)
    return "stable", round(slope, 4)
