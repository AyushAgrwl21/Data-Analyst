"""
Insight agent — generates insights, trends, anomalies, and recommendations via Gemini.

Uses structured prompts, JSON output, retry logic, and Pydantic validation.
"""

from __future__ import annotations

import logging

from pydantic import BaseModel, Field

from app.agents.prompt_templates import INSIGHT_SYSTEM_PROMPT, build_insight_user_prompt
from app.schemas.chart import VisualizationResponse
from app.schemas.eda import EDAResponse
from app.schemas.insights import InsightItem, InsightResponse
from app.services.llm_service import LLMService

logger = logging.getLogger(__name__)


class _GeminiInsightPayload(BaseModel):
    """Intermediate schema matching the expected Gemini JSON response."""

    key_insights: list[InsightItem] = Field(default_factory=list)
    trends: list[InsightItem] = Field(default_factory=list)
    anomalies: list[InsightItem] = Field(default_factory=list)
    recommendations: list[InsightItem] = Field(default_factory=list)


class InsightAgent:
    """Produces AI-driven insights from dataset, EDA, and visualization context."""

    def __init__(self, llm_service: LLMService | None = None) -> None:
        self._llm = llm_service or LLMService()

    async def generate(
        self,
        *,
        dataset_id: str,
        dataset_summary: dict,
        eda_result: EDAResponse,
        visualization_result: VisualizationResponse,
    ) -> InsightResponse:
        """Generate structured insights using the Gemini API."""
        logger.info("Generating insights for dataset_id=%s", dataset_id)

        user_prompt = build_insight_user_prompt(
            dataset_id=dataset_id,
            dataset_summary=dataset_summary,
            eda_results=eda_result.model_dump(mode="json"),
            visualization_metadata=visualization_result.model_dump(mode="json"),
        )

        payload = await self._llm.generate_json(
            system_prompt=INSIGHT_SYSTEM_PROMPT,
            user_prompt=user_prompt,
            response_model=_GeminiInsightPayload,
        )

        result = InsightResponse(
            dataset_id=dataset_id,
            key_insights=payload.key_insights,
            trends=payload.trends,
            anomalies=payload.anomalies,
            recommendations=payload.recommendations,
        )

        logger.info(
            "Insights generated dataset_id=%s insights=%d trends=%d anomalies=%d recommendations=%d",
            dataset_id,
            len(result.key_insights),
            len(result.trends),
            len(result.anomalies),
            len(result.recommendations),
        )
        return result

    def generate_fallback(
        self,
        *,
        dataset_id: str,
        eda_result: EDAResponse,
    ) -> InsightResponse:
        """
        Rule-based fallback when Gemini is unavailable (tests / offline mode).

        Derives basic insights directly from EDA results.
        """
        key_insights: list[InsightItem] = []
        trends: list[InsightItem] = []
        anomalies: list[InsightItem] = []
        recommendations: list[InsightItem] = []

        if eda_result.correlation_analysis.strong_correlations:
            pair = eda_result.correlation_analysis.strong_correlations[0]
            key_insights.append(
                InsightItem(
                    title="Strong feature correlation detected",
                    description=(
                        f"Columns '{pair.column_a}' and '{pair.column_b}' "
                        f"have a correlation of {pair.correlation}."
                    ),
                )
            )

        for trend in eda_result.trend_summaries.columns:
            trends.append(
                InsightItem(
                    title=f"{trend.column} trend is {trend.direction}",
                    description=(
                        f"Monthly frequency for '{trend.column}' shows a "
                        f"{trend.direction} pattern (slope={trend.slope})."
                    ),
                )
            )

        for column_summary in eda_result.category_summaries.columns:
            if column_summary.null_count > 0:
                anomalies.append(
                    InsightItem(
                        title=f"Missing values in {column_summary.column}",
                        description=(
                            f"Column '{column_summary.column}' has "
                            f"{column_summary.null_count} missing values."
                        ),
                        severity="medium",
                    )
                )

        if eda_result.distribution_analysis.columns:
            skewed = [
                item
                for item in eda_result.distribution_analysis.columns
                if item.distribution_hint != "approximately symmetric"
            ]
            if skewed:
                recommendations.append(
                    InsightItem(
                        title="Consider transforming skewed features",
                        description=(
                            f"Skewed columns detected: "
                            f"{', '.join(item.column for item in skewed[:3])}."
                        ),
                    )
                )

        if not recommendations:
            recommendations.append(
                InsightItem(
                    title="Proceed with modeling",
                    description="Dataset appears suitable for further analysis and modeling.",
                )
            )

        return InsightResponse(
            dataset_id=dataset_id,
            key_insights=key_insights,
            trends=trends,
            anomalies=anomalies,
            recommendations=recommendations,
        )
