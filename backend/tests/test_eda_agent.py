"""Unit tests for the EDA agent."""

import json

import pandas as pd
import pytest

from app.agents.eda_agent import EDAAgent


@pytest.fixture
def agent() -> EDAAgent:
    return EDAAgent()


@pytest.fixture
def sample_dataframe() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "name": ["Alice", "Bob", "Carol", "Alice"],
            "age": [30, 25, 28, 30],
            "salary": [75000.0, 68000.0, None, 75000.0],
            "city": ["NY", "London", "Paris", "NY"],
            "joined": pd.to_datetime(
                ["2023-01-15", "2023-02-20", "2023-03-10", "2023-01-15"]
            ),
        }
    )


def test_eda_returns_json_serializable_result(
    agent: EDAAgent,
    sample_dataframe: pd.DataFrame,
) -> None:
    result = agent.analyze(sample_dataframe, dataset_id="eda-test")
    payload = json.loads(result.model_dump_json())

    assert payload["dataset_id"] == "eda-test"
    assert payload["row_count"] == 4
    assert "descriptive_statistics" in payload
    assert "correlation_analysis" in payload
    assert "distribution_analysis" in payload
    assert "category_summaries" in payload
    assert "trend_summaries" in payload


def test_descriptive_statistics(agent: EDAAgent, sample_dataframe: pd.DataFrame) -> None:
    result = agent.analyze(sample_dataframe, dataset_id="eda-test")

    assert len(result.descriptive_statistics.numerical) >= 2
    assert len(result.descriptive_statistics.categorical) >= 1
    assert len(result.descriptive_statistics.datetime) >= 1

    age_stats = next(
        item for item in result.descriptive_statistics.numerical if item.column == "age"
    )
    assert age_stats.mean == 28.25


def test_correlation_analysis(agent: EDAAgent, sample_dataframe: pd.DataFrame) -> None:
    result = agent.analyze(sample_dataframe, dataset_id="eda-test")

    assert result.correlation_analysis.method == "pearson"
    assert len(result.correlation_analysis.pairs) >= 1


def test_distribution_analysis(agent: EDAAgent, sample_dataframe: pd.DataFrame) -> None:
    result = agent.analyze(sample_dataframe, dataset_id="eda-test")

    assert len(result.distribution_analysis.columns) >= 1
    assert result.distribution_analysis.columns[0].distribution_hint in {
        "approximately symmetric",
        "right-skewed",
        "left-skewed",
        "unknown",
    }


def test_category_summaries(agent: EDAAgent, sample_dataframe: pd.DataFrame) -> None:
    result = agent.analyze(sample_dataframe, dataset_id="eda-test")

    city_summary = next(
        item for item in result.category_summaries.columns if item.column == "city"
    )
    assert city_summary.unique_count == 3
    assert len(city_summary.top_categories) >= 1


def test_trend_summaries(agent: EDAAgent, sample_dataframe: pd.DataFrame) -> None:
    result = agent.analyze(sample_dataframe, dataset_id="eda-test")

    assert len(result.trend_summaries.columns) >= 1
    joined_trend = result.trend_summaries.columns[0]
    assert joined_trend.granularity == "monthly"
    assert joined_trend.direction in {"increasing", "decreasing", "stable"}
