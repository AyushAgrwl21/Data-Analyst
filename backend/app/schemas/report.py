"""Report generation request/response schemas."""

from typing import Any

from pydantic import BaseModel, Field


class ReportSection(BaseModel):
    """A single report section with title and body content."""

    title: str
    content: str
    items: list[dict[str, Any]] = Field(default_factory=list)


class ReportContext(BaseModel):
    """All data required to render a full analysis report."""

    dataset_id: str
    original_filename: str
    generated_at: str
    executive_summary: str
    dataset_overview: dict[str, Any]
    data_quality: dict[str, Any]
    eda_results: dict[str, Any]
    visualizations: list[dict[str, Any]] = Field(default_factory=list)
    insights: dict[str, Any] = Field(default_factory=dict)
    recommendations: list[dict[str, Any]] = Field(default_factory=list)


class ReportResponse(BaseModel):
    """Paths to generated report artifacts."""

    dataset_id: str
    html_path: str
    pdf_path: str
    file_size_bytes_html: int
    file_size_bytes_pdf: int
