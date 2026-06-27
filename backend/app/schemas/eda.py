"""EDA response schemas — JSON-serializable structured output."""

from pydantic import BaseModel, Field


class NumericalDescriptiveStats(BaseModel):
    """Descriptive statistics for a numerical column."""

    column: str
    count: int
    mean: float | None = None
    std: float | None = None
    min: float | None = None
    q1: float | None = None
    median: float | None = None
    q3: float | None = None
    max: float | None = None


class CategoricalDescriptiveStats(BaseModel):
    """Descriptive statistics for a categorical column."""

    column: str
    count: int
    unique: int
    top_value: str | None = None
    top_frequency: int | None = None
    null_count: int = 0


class DatetimeDescriptiveStats(BaseModel):
    """Descriptive statistics for a datetime column."""

    column: str
    count: int
    min: str | None = None
    max: str | None = None
    null_count: int = 0


class DescriptiveStatistics(BaseModel):
    """Dataset-wide descriptive statistics."""

    numerical: list[NumericalDescriptiveStats] = Field(default_factory=list)
    categorical: list[CategoricalDescriptiveStats] = Field(default_factory=list)
    datetime: list[DatetimeDescriptiveStats] = Field(default_factory=list)


class CorrelationPair(BaseModel):
    """Correlation coefficient between two numerical columns."""

    column_a: str
    column_b: str
    correlation: float


class CorrelationAnalysis(BaseModel):
    """Correlation analysis for numerical features."""

    method: str = "pearson"
    pairs: list[CorrelationPair] = Field(default_factory=list)
    strong_correlations: list[CorrelationPair] = Field(default_factory=list)


class DistributionSummary(BaseModel):
    """Distribution shape metrics for a numerical column."""

    column: str
    skewness: float | None = None
    kurtosis: float | None = None
    distribution_hint: str


class DistributionAnalysis(BaseModel):
    """Distribution analysis across numerical columns."""

    columns: list[DistributionSummary] = Field(default_factory=list)


class CategorySummary(BaseModel):
    """Value frequency summary for a categorical column."""

    column: str
    unique_count: int
    null_count: int
    top_categories: list[dict[str, int | str]]


class CategorySummaries(BaseModel):
    """Summaries for all categorical columns."""

    columns: list[CategorySummary] = Field(default_factory=list)


class TrendPoint(BaseModel):
    """Single point in a datetime trend series."""

    period: str
    value: float


class TrendSummary(BaseModel):
    """Trend summary for a datetime column."""

    column: str
    granularity: str
    direction: str
    slope: float | None = None
    points: list[TrendPoint] = Field(default_factory=list)


class TrendSummaries(BaseModel):
    """Trend summaries for datetime columns."""

    columns: list[TrendSummary] = Field(default_factory=list)


class EDAResponse(BaseModel):
    """Full exploratory data analysis result — JSON output only."""

    dataset_id: str
    row_count: int
    column_count: int
    descriptive_statistics: DescriptiveStatistics
    correlation_analysis: CorrelationAnalysis
    distribution_analysis: DistributionAnalysis
    category_summaries: CategorySummaries
    trend_summaries: TrendSummaries
