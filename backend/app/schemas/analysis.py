"""Analysis response schemas."""

from enum import StrEnum

from pydantic import BaseModel, Field


class ColumnType(StrEnum):
    """High-level semantic classification of a dataset column."""

    NUMERICAL = "numerical"
    CATEGORICAL = "categorical"
    DATETIME = "datetime"


class NumericalColumnStats(BaseModel):
    """Summary statistics for a numerical column."""

    min: float | None = None
    max: float | None = None
    mean: float | None = None
    median: float | None = None
    std: float | None = None


class CategoricalValueCount(BaseModel):
    """Frequency count for a categorical value."""

    value: str
    count: int


class CategoricalColumnStats(BaseModel):
    """Summary statistics for a categorical column."""

    top_values: list[CategoricalValueCount] = Field(default_factory=list)


class DatetimeColumnStats(BaseModel):
    """Summary statistics for a datetime column."""

    min: str | None = None
    max: str | None = None


class ColumnAnalysis(BaseModel):
    """Per-column analysis result."""

    name: str
    dtype: str
    column_type: ColumnType
    null_count: int
    null_percentage: float = Field(ge=0.0, le=100.0)
    unique_count: int
    numerical_stats: NumericalColumnStats | None = None
    categorical_stats: CategoricalColumnStats | None = None
    datetime_stats: DatetimeColumnStats | None = None


class AnalysisSummary(BaseModel):
    """Dataset-level summary of column groups and data quality."""

    column_names: list[str]
    numerical_columns: list[str]
    categorical_columns: list[str]
    datetime_columns: list[str]
    total_missing_values: int
    columns_with_missing_values: list[str]


class DatasetAnalysisResponse(BaseModel):
    """Structured JSON response for dataset analysis."""

    dataset_id: str
    row_count: int
    column_count: int
    duplicate_row_count: int
    memory_usage_bytes: int
    summary: AnalysisSummary
    columns: list[ColumnAnalysis]
