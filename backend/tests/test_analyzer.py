"""Unit tests for the dataset analyzer module."""

import json

import pandas as pd
import pytest

from app.schemas.analysis import ColumnType, DatasetAnalysisResponse
from app.services.analyzer import DatasetAnalyzer


@pytest.fixture
def analyzer() -> DatasetAnalyzer:
    return DatasetAnalyzer()


@pytest.fixture
def mixed_dataframe() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "name": ["Alice", "Bob", "Carol", "Alice"],
            "age": [30, 25, 28, 30],
            "city": ["New York", "London", "Paris", "New York"],
            "salary": [75000.5, None, 68000.0, 75000.5],
            "joined": pd.to_datetime(
                ["2023-01-15", "2023-02-20", "2023-03-10", "2023-01-15"]
            ),
            "is_active": [True, False, True, True],
        }
    )


def test_analyze_returns_structured_response(
    analyzer: DatasetAnalyzer,
    mixed_dataframe: pd.DataFrame,
) -> None:
    result = analyzer.analyze(mixed_dataframe, dataset_id="test-123")

    assert isinstance(result, DatasetAnalysisResponse)
    assert result.dataset_id == "test-123"
    assert result.row_count == 4
    assert result.column_count == 6
    assert result.duplicate_row_count == 1
    assert result.memory_usage_bytes > 0


def test_summary_contains_column_groups(
    analyzer: DatasetAnalyzer,
    mixed_dataframe: pd.DataFrame,
) -> None:
    result = analyzer.analyze(mixed_dataframe, dataset_id="test-123")

    assert result.summary.column_names == [
        "name",
        "age",
        "city",
        "salary",
        "joined",
        "is_active",
    ]
    assert result.summary.numerical_columns == ["age", "salary"]
    assert result.summary.categorical_columns == ["name", "city", "is_active"]
    assert result.summary.datetime_columns == ["joined"]


def test_missing_values_detected(
    analyzer: DatasetAnalyzer,
    mixed_dataframe: pd.DataFrame,
) -> None:
    result = analyzer.analyze(mixed_dataframe, dataset_id="test-123")

    salary = next(column for column in result.columns if column.name == "salary")
    assert salary.null_count == 1
    assert salary.null_percentage == 25.0
    assert "salary" in result.summary.columns_with_missing_values
    assert result.summary.total_missing_values == 1


def test_numerical_column_stats(
    analyzer: DatasetAnalyzer,
    mixed_dataframe: pd.DataFrame,
) -> None:
    result = analyzer.analyze(mixed_dataframe, dataset_id="test-123")

    age = next(column for column in result.columns if column.name == "age")
    assert age.column_type == ColumnType.NUMERICAL
    assert age.numerical_stats is not None
    assert age.numerical_stats.min == 25.0
    assert age.numerical_stats.max == 30.0
    assert age.numerical_stats.mean == 28.25


def test_categorical_column_stats(
    analyzer: DatasetAnalyzer,
    mixed_dataframe: pd.DataFrame,
) -> None:
    result = analyzer.analyze(mixed_dataframe, dataset_id="test-123")

    city = next(column for column in result.columns if column.name == "city")
    assert city.column_type == ColumnType.CATEGORICAL
    assert city.categorical_stats is not None
    assert len(city.categorical_stats.top_values) == 3
    assert city.categorical_stats.top_values[0].value == "New York"
    assert city.categorical_stats.top_values[0].count == 2


def test_datetime_column_stats(
    analyzer: DatasetAnalyzer,
    mixed_dataframe: pd.DataFrame,
) -> None:
    result = analyzer.analyze(mixed_dataframe, dataset_id="test-123")

    joined = next(column for column in result.columns if column.name == "joined")
    assert joined.column_type == ColumnType.DATETIME
    assert joined.datetime_stats is not None
    assert joined.datetime_stats.min is not None
    assert joined.datetime_stats.max is not None


def test_datetime_like_string_column_classified_as_datetime(
    analyzer: DatasetAnalyzer,
) -> None:
    dataframe = pd.DataFrame(
        {
            "event_date": [
                "2024-01-01",
                "2024-02-01",
                "2024-03-01",
                "2024-04-01",
            ]
        }
    )

    result = analyzer.analyze(dataframe, dataset_id="dates")
    event_date = result.columns[0]

    assert event_date.column_type == ColumnType.DATETIME
    assert event_date.dtype in {"object", "str"}


def test_response_serializes_to_json(
    analyzer: DatasetAnalyzer,
    mixed_dataframe: pd.DataFrame,
) -> None:
    result = analyzer.analyze(mixed_dataframe, dataset_id="test-123")
    payload = json.loads(result.model_dump_json())

    assert payload["dataset_id"] == "test-123"
    assert payload["summary"]["numerical_columns"] == ["age", "salary"]
    assert isinstance(payload["columns"], list)
    assert len(payload["columns"]) == 6


def test_duplicate_rows_counted(analyzer: DatasetAnalyzer) -> None:
    dataframe = pd.DataFrame({"a": [1, 1, 2], "b": ["x", "x", "y"]})
    result = analyzer.analyze(dataframe, dataset_id="dup-test")

    assert result.duplicate_row_count == 1


def test_boolean_column_classified_as_categorical(analyzer: DatasetAnalyzer) -> None:
    dataframe = pd.DataFrame({"flag": [True, False, True]})
    result = analyzer.analyze(dataframe, dataset_id="bool-test")

    flag = result.columns[0]
    assert flag.column_type == ColumnType.CATEGORICAL
    assert flag.categorical_stats is not None
