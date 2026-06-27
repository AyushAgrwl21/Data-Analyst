"""Chart and visualization response schemas."""

from enum import StrEnum

from pydantic import BaseModel, Field


class ChartType(StrEnum):
    """Supported Plotly chart types."""

    HISTOGRAM = "histogram"
    BOX_PLOT = "box_plot"
    BAR_CHART = "bar_chart"
    LINE_CHART = "line_chart"
    HEATMAP = "heatmap"


class ChartMetadata(BaseModel):
    """Metadata for a generated Plotly chart saved as HTML."""

    chart_id: str
    dataset_id: str
    title: str
    chart_type: ChartType
    columns: list[str]
    html_path: str
    file_size_bytes: int


class VisualizationResponse(BaseModel):
    """Collection of generated chart metadata for a dataset."""

    dataset_id: str
    chart_count: int
    charts: list[ChartMetadata] = Field(default_factory=list)
