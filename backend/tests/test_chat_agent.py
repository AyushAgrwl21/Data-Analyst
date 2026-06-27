"""Unit tests for Chat With Data agent."""

from pathlib import Path

import pandas as pd
import pytest

from app.agents.chat_agent import ChatWithDataAgent, SafePandasExecutor
from app.core.exceptions import DataValidationError
from app.schemas.chat import AllowedOperation, ChatIntent, QueryPlan

FIXTURES_DIR = Path(__file__).parent / "fixtures"
SALES_CSV = FIXTURES_DIR / "sales_dataset.csv"


@pytest.fixture
def sales_dataframe() -> pd.DataFrame:
    return pd.read_csv(SALES_CSV)


@pytest.fixture
def chat_agent() -> ChatWithDataAgent:
    return ChatWithDataAgent()


@pytest.mark.asyncio
async def test_highest_sales_by_region(
    chat_agent: ChatWithDataAgent,
    sales_dataframe: pd.DataFrame,
) -> None:
    response = await chat_agent.query(
        dataframe=sales_dataframe,
        dataset_id="sales-test",
        question="Which region has highest sales?",
        use_gemini=False,
    )

    assert response.intent == ChatIntent.RANKING
    assert response.operation == AllowedOperation.GROUPBY_MAX
    assert "East" in response.answer
    assert response.row_count >= 1
    assert "region" in response.columns_used


@pytest.mark.asyncio
async def test_monthly_revenue(
    chat_agent: ChatWithDataAgent,
    sales_dataframe: pd.DataFrame,
) -> None:
    response = await chat_agent.query(
        dataframe=sales_dataframe,
        dataset_id="sales-test",
        question="Show monthly revenue.",
        use_gemini=False,
    )

    assert response.intent == ChatIntent.TIME_SERIES
    assert response.operation == AllowedOperation.TIME_SERIES_SUM
    assert response.row_count >= 1
    assert any("period" in row for row in response.data)


@pytest.mark.asyncio
async def test_find_anomalies(
    chat_agent: ChatWithDataAgent,
    sales_dataframe: pd.DataFrame,
) -> None:
    response = await chat_agent.query(
        dataframe=sales_dataframe,
        dataset_id="sales-test",
        question="Find anomalies in sales.",
        use_gemini=False,
    )

    assert response.intent == ChatIntent.ANOMALY
    assert response.operation == AllowedOperation.ANOMALY_IQR
    assert response.row_count >= 1
    assert "anomalous" in response.answer.lower()


def test_rejects_invalid_column(sales_dataframe: pd.DataFrame) -> None:
    executor = SafePandasExecutor()
    plan = QueryPlan(
        intent=ChatIntent.RANKING,
        operation=AllowedOperation.GROUPBY_MAX,
        group_column="not_a_real_column",
        value_column="sales",
    )

    with pytest.raises(DataValidationError, match="Unknown column"):
        executor.execute(sales_dataframe, plan)


def test_rejects_invalid_operation_via_payload(
    sales_dataframe: pd.DataFrame,
) -> None:
    from app.agents.chat_agent import IntentInterpreter, _GeminiQueryPlanPayload

    interpreter = IntentInterpreter()
    payload = _GeminiQueryPlanPayload(
        intent="aggregation",
        operation="drop_table",
        group_column="region",
        value_column="sales",
    )

    with pytest.raises(DataValidationError, match="Invalid LLM operation"):
        interpreter.payload_to_plan(payload, sales_dataframe)


@pytest.mark.asyncio
async def test_rejects_mismatched_column_concepts(
    chat_agent: ChatWithDataAgent,
) -> None:
    """Questions about region/sales should not silently use unrelated columns."""
    dataframe = pd.DataFrame(
        {
            "employee_id": [1, 2, 3],
            "department": ["HR", "IT", "Finance"],
            "hours_logged": [40, 38, 42],
        }
    )

    response = await chat_agent.query(
        dataframe=dataframe,
        dataset_id="mismatch-test",
        question="Which region has highest sales?",
        use_gemini=False,
    )

    assert "no matching columns" in response.answer.lower() or "available columns" in response.answer.lower()
    assert response.row_count == 0


def test_suggest_questions_uses_schema(chat_agent: ChatWithDataAgent, sales_dataframe: pd.DataFrame) -> None:
    suggestions = chat_agent._interpreter.suggest_questions(sales_dataframe)
    assert len(suggestions) >= 1
    assert any("region" in s.lower() or "sales" in s.lower() or "revenue" in s.lower() for s in suggestions)
    """All operations must be explicit enum members — no dynamic execution."""
    assert "eval" not in [op.value for op in AllowedOperation]
    assert "exec" not in [op.value for op in AllowedOperation]
