"""Unit tests for the data cleaning agent."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from app.agents.cleaning_agent import DataCleaningAgent


@pytest.fixture
def agent() -> DataCleaningAgent:
    return DataCleaningAgent()


@pytest.fixture
def dirty_dataframe() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "name": ["Alice", "Bob", None, "Alice", "Carol"],
            "age": ["30", "25", "28", "30", "9999"],
            "score": [88.0, None, 91.0, 88.0, 500.0],
            "city": ["NY", "London", "Paris", "NY", "Berlin"],
        }
    )


def test_removes_duplicate_rows(agent: DataCleaningAgent, dirty_dataframe: pd.DataFrame) -> None:
    cleaned, result = agent.clean(dirty_dataframe, dataset_id="dup-test")

    assert cleaned.shape[0] == 4
    assert result.summary.duplicates_removed == 1
    assert any(action.action == "removed_duplicates" for action in result.summary.actions)


def test_imputes_missing_values(agent: DataCleaningAgent, dirty_dataframe: pd.DataFrame) -> None:
    cleaned, result = agent.clean(dirty_dataframe, dataset_id="missing-test")

    assert cleaned["name"].isna().sum() == 0
    assert cleaned["score"].isna().sum() == 0
    assert result.summary.missing_values_after == 0
    assert result.summary.missing_values_before > 0


def test_converts_incorrect_numeric_types(
    agent: DataCleaningAgent,
    dirty_dataframe: pd.DataFrame,
) -> None:
    cleaned, result = agent.clean(dirty_dataframe, dataset_id="dtype-test")

    assert pd.api.types.is_numeric_dtype(cleaned["age"])
    assert "age" in result.summary.columns_type_corrected


def test_handles_outliers(agent: DataCleaningAgent) -> None:
    rng = np.random.default_rng(42)
    values = np.concatenate([rng.normal(50, 5, 100), np.array([500.0, -200.0])])
    dataframe = pd.DataFrame({"metric": values})

    cleaned, result = agent.clean(dataframe, dataset_id="outlier-test")

    assert result.summary.outliers_handled >= 1
    assert cleaned["metric"].max() < 500.0
    assert any(action.action == "capped_outliers" for action in result.summary.actions)


def test_handles_outliers_on_int64_columns(agent: DataCleaningAgent) -> None:
    """Integer columns must not crash when outlier capping produces floats."""
    rng = np.random.default_rng(7)
    values = np.concatenate([rng.integers(10, 50, 200), np.array([9999, -5000])])
    dataframe = pd.DataFrame({"units": values.astype("int64")})

    cleaned, result = agent.clean(dataframe, dataset_id="int-outlier-test")

    assert result.summary.outliers_handled >= 1
    assert cleaned["units"].max() < 9999
    assert pd.api.types.is_float_dtype(cleaned["units"])


def test_imputes_integer_columns_without_dtype_error(agent: DataCleaningAgent) -> None:
    """Median imputation on int64 columns must not fail when values become floats."""
    dataframe = pd.DataFrame({"quantity": pd.array([10, 20, None, 40, 50], dtype="Int64")})

    cleaned, result = agent.clean(dataframe, dataset_id="int-impute-test")

    assert cleaned["quantity"].isna().sum() == 0
    assert result.summary.missing_values_after == 0


def test_quality_score_in_valid_range(
    agent: DataCleaningAgent,
    dirty_dataframe: pd.DataFrame,
) -> None:
    _, result = agent.clean(dirty_dataframe, dataset_id="quality-test")

    assert 0.0 <= result.quality_score <= 100.0


def test_quality_score_improves_after_cleaning(agent: DataCleaningAgent) -> None:
    dataframe = pd.DataFrame(
        {
            "value": [1.0, None, 1.0, None, 1000.0],
            "label": ["a", "b", None, "a", "c"],
        }
    )

    _, result = agent.clean(dataframe, dataset_id="improve-test")

    assert result.summary.missing_values_after < result.summary.missing_values_before
    assert result.quality_score >= 70.0


def test_returns_structured_cleaning_summary(
    agent: DataCleaningAgent,
    dirty_dataframe: pd.DataFrame,
) -> None:
    _, result = agent.clean(dirty_dataframe, dataset_id="summary-test")

    payload = json.loads(result.model_dump_json())
    assert payload["dataset_id"] == "summary-test"
    assert "summary" in payload
    assert "quality_score" in payload
    assert isinstance(payload["summary"]["actions"], list)
    assert payload["summary"]["original_row_count"] == 5


def test_clean_and_save_writes_csv(
    agent: DataCleaningAgent,
    dirty_dataframe: pd.DataFrame,
    tmp_path: Path,
) -> None:
    cleaned, result = agent.clean_and_save(
        dirty_dataframe,
        dataset_id="save-test",
        output_dir=tmp_path,
    )

    output_path = Path(result.cleaned_file_path)
    assert output_path.exists()
    assert output_path.name == "cleaned_save-test.csv"

    reloaded = pd.read_csv(output_path)
    assert reloaded.shape[0] == cleaned.shape[0]
    assert reloaded.shape[1] == cleaned.shape[1]
