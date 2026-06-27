"""Insight agent response schemas."""

from pydantic import BaseModel, Field


class InsightItem(BaseModel):
    """A single insight, trend, anomaly, or recommendation."""

    title: str
    description: str
    severity: str | None = Field(
        default=None,
        description="Optional severity: low, medium, high",
    )


class InsightResponse(BaseModel):
    """Structured JSON insight output from the Gemini-powered agent."""

    dataset_id: str
    key_insights: list[InsightItem] = Field(default_factory=list)
    trends: list[InsightItem] = Field(default_factory=list)
    anomalies: list[InsightItem] = Field(default_factory=list)
    recommendations: list[InsightItem] = Field(default_factory=list)
