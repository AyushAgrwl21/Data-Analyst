"""Unit tests for the insight agent and LLM service."""

import json
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from app.agents.eda_agent import EDAAgent
from app.agents.insight_agent import InsightAgent, _GeminiInsightPayload
from app.schemas.chart import ChartType, ChartMetadata, VisualizationResponse
from app.schemas.insights import InsightItem, InsightResponse
from app.services.llm_service import LLMService


@pytest.fixture
def eda_result() -> object:
    dataframe = pd.DataFrame(
        {
            "category": ["A", "B", "A"],
            "value": [10.0, 20.0, 15.0],
            "event_date": pd.to_datetime(["2024-01-01", "2024-02-01", "2024-03-01"]),
        }
    )
    return EDAAgent().analyze(dataframe, dataset_id="insight-test")


@pytest.fixture
def visualization_result() -> VisualizationResponse:
    return VisualizationResponse(
        dataset_id="insight-test",
        chart_count=1,
        charts=[
            ChartMetadata(
                chart_id="chart-1",
                dataset_id="insight-test",
                title="Histogram — value",
                chart_type=ChartType.HISTOGRAM,
                columns=["value"],
                html_path="uploads/charts/insight-test/histogram.html",
                file_size_bytes=1024,
            )
        ],
    )


def test_fallback_insights(eda_result: object) -> None:
    agent = InsightAgent(llm_service=MagicMock())
    result = agent.generate_fallback(dataset_id="insight-test", eda_result=eda_result)

    assert isinstance(result, InsightResponse)
    assert result.dataset_id == "insight-test"
    assert isinstance(result.recommendations, list)
    assert len(result.recommendations) >= 1


@pytest.mark.asyncio
async def test_generate_with_mocked_gemini(
    eda_result: object,
    visualization_result: VisualizationResponse,
) -> None:
    mock_llm = MagicMock()
    mock_payload = _GeminiInsightPayload(
        key_insights=[
            InsightItem(title="Insight 1", description="Dataset has numeric and categorical features.")
        ],
        trends=[InsightItem(title="Trend 1", description="Values vary across categories.")],
        anomalies=[InsightItem(title="Anomaly 1", description="None detected.", severity="low")],
        recommendations=[InsightItem(title="Rec 1", description="Explore correlations further.")],
    )

    async def _mock_generate_json(**kwargs: object) -> _GeminiInsightPayload:
        return mock_payload

    mock_llm.generate_json = _mock_generate_json
    agent = InsightAgent(llm_service=mock_llm)

    result = await agent.generate(
        dataset_id="insight-test",
        dataset_summary={"filename": "test.csv", "row_count": 3},
        eda_result=eda_result,
        visualization_result=visualization_result,
    )

    assert len(result.key_insights) == 1
    assert len(result.trends) == 1
    assert len(result.anomalies) == 1
    assert len(result.recommendations) == 1


def test_llm_service_extracts_json_from_code_block() -> None:
    service = LLMService()
    raw = """```json
{"key_insights": [], "trends": [], "anomalies": [], "recommendations": []}
```"""
    payload = service._extract_json(raw)
    assert payload == {
        "key_insights": [],
        "trends": [],
        "anomalies": [],
        "recommendations": [],
    }


def test_llm_service_validates_payload() -> None:
    service = LLMService()
    payload = service._extract_json(
        json.dumps(
            {
                "key_insights": [{"title": "T", "description": "D"}],
                "trends": [],
                "anomalies": [],
                "recommendations": [],
            }
        )
    )
    validated = _GeminiInsightPayload.model_validate(payload)
    assert validated.key_insights[0].title == "T"


def test_prompt_template_builds_context() -> None:
    from app.agents.prompt_templates import build_insight_user_prompt

    prompt = build_insight_user_prompt(
        dataset_id="abc",
        dataset_summary={"row_count": 10},
        eda_results={"row_count": 10},
        visualization_metadata={"chart_count": 2},
    )
    assert "abc" in prompt
    assert "Dataset Summary" in prompt
    assert "EDA Results" in prompt
