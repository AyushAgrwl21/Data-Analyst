"""Unit tests for the visualization agent."""

from pathlib import Path

import pandas as pd
import pytest

from app.agents.visualization_agent import VisualizationAgent
from app.schemas.chart import ChartType


@pytest.fixture
def agent() -> VisualizationAgent:
    return VisualizationAgent()


@pytest.fixture
def sample_dataframe() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "category": ["A", "B", "A", "C", "B"],
            "value": [10.0, 20.0, 15.0, 100.0, 25.0],
            "score": [1.0, 2.0, 3.0, 4.0, 5.0],
            "event_date": pd.to_datetime(
                ["2024-01-01", "2024-02-01", "2024-03-01", "2024-04-01", "2024-05-01"]
            ),
        }
    )


def test_generates_all_chart_types(
    agent: VisualizationAgent,
    sample_dataframe: pd.DataFrame,
    tmp_path: Path,
) -> None:
    result = agent.generate(sample_dataframe, "viz-test", tmp_path)

    chart_types = {chart.chart_type for chart in result.charts}
    assert ChartType.HISTOGRAM in chart_types
    assert ChartType.BOX_PLOT in chart_types
    assert ChartType.BAR_CHART in chart_types
    assert ChartType.LINE_CHART in chart_types
    assert ChartType.HEATMAP in chart_types


def test_saves_html_files(
    agent: VisualizationAgent,
    sample_dataframe: pd.DataFrame,
    tmp_path: Path,
) -> None:
    result = agent.generate(sample_dataframe, "viz-test", tmp_path)

    for chart in result.charts:
        html_path = Path(chart.html_path)
        assert html_path.exists()
        assert html_path.suffix == ".html"
        assert chart.file_size_bytes > 0
        assert chart.dataset_id == "viz-test"


def test_returns_chart_metadata(
    agent: VisualizationAgent,
    sample_dataframe: pd.DataFrame,
    tmp_path: Path,
) -> None:
    result = agent.generate(sample_dataframe, "viz-test", tmp_path)

    assert result.chart_count == len(result.charts)
    assert result.chart_count >= 5
    first = result.charts[0]
    assert first.chart_id
    assert first.title
    assert len(first.columns) >= 1
