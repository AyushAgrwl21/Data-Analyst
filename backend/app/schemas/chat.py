"""Chat query request/response schemas."""

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class ChatIntent(StrEnum):
    """High-level intent categories for natural-language questions."""

    AGGREGATION = "aggregation"
    TIME_SERIES = "time_series"
    ANOMALY = "anomaly"
    FILTER = "filter"
    SUMMARY = "summary"
    RANKING = "ranking"
    UNKNOWN = "unknown"


class AllowedOperation(StrEnum):
    """Allow-listed pandas operations — no arbitrary code execution."""

    GROUPBY_MAX = "groupby_max"
    GROUPBY_MIN = "groupby_min"
    GROUPBY_SUM = "groupby_sum"
    GROUPBY_MEAN = "groupby_mean"
    GROUPBY_COUNT = "groupby_count"
    TIME_SERIES_SUM = "time_series_sum"
    TIME_SERIES_MEAN = "time_series_mean"
    TIME_SERIES_COUNT = "time_series_count"
    ANOMALY_IQR = "anomaly_iqr"
    ANOMALY_ZSCORE = "anomaly_zscore"
    FILTER_EQUALS = "filter_equals"
    SORT_DESC = "sort_desc"
    DESCRIBE = "describe"
    VALUE_COUNTS = "value_counts"
    HEAD = "head"


class QueryPlan(BaseModel):
    """Validated execution plan derived from user intent."""

    intent: ChatIntent
    operation: AllowedOperation
    group_column: str | None = None
    value_column: str | None = None
    date_column: str | None = None
    filter_value: str | None = None
    frequency: str = Field(default="monthly", description="monthly|weekly|daily|yearly")
    limit: int = Field(default=10, ge=1, le=100)
    explanation: str = Field(default="", description="Why this plan was chosen")


class ChatQueryRequest(BaseModel):
    """Incoming chat question for a dataset."""

    question: str = Field(min_length=3, max_length=500)


class ChatQueryResponse(BaseModel):
    """Structured answer from the Chat With Data agent."""

    dataset_id: str
    question: str
    intent: ChatIntent
    operation: AllowedOperation
    answer: str
    plan: QueryPlan
    columns_used: list[str] = Field(default_factory=list)
    row_count: int = 0
    data: list[dict[str, Any]] = Field(default_factory=list)
