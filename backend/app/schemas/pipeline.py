"""Pipeline response schemas."""

from typing import Any

from pydantic import BaseModel, Field


class PipelineResponse(BaseModel):
    """Result of a full LangGraph pipeline run."""

    dataset_id: str
    status: str
    error: str | None = None
    failed_steps: list[str] = Field(default_factory=list)
    execution_log: list[dict[str, Any]] = Field(default_factory=list)
    analysis_result: dict[str, Any] | None = None
    cleaning_result: dict[str, Any] | None = None
    eda_result: dict[str, Any] | None = None
    visualization_result: dict[str, Any] | None = None
    insight_result: dict[str, Any] | None = None
