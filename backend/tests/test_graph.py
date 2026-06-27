"""Unit tests for LangGraph pipeline state and graph."""

from pathlib import Path

import pytest

from app.agents.graph import (
    AnalysisPipelineGraph,
    create_analysis_pipeline,
    get_pipeline_workflow_description,
)
from app.agents.state import create_initial_state

FIXTURES_DIR = Path(__file__).parent / "fixtures"
SAMPLE_CSV = FIXTURES_DIR / "mixed_dataset.csv"


def test_create_initial_state() -> None:
    state = create_initial_state(
        dataset_id="abc-123",
        file_path="/tmp/data.csv",
        original_filename="data.csv",
        use_gemini=False,
        max_retries=3,
    )
    assert state["dataset_id"] == "abc-123"
    assert state["current_step"] == "analyzer"
    assert state["status"] == "running"
    assert state["max_retries"] == 3
    assert state["execution_log"] == []
    assert state["failed_steps"] == []


def test_workflow_description() -> None:
    desc = get_pipeline_workflow_description()
    assert desc["name"] == "Agentic Data Analysis Pipeline"
    assert desc["nodes"] == [
        "analyzer",
        "cleaner",
        "eda",
        "visualization",
        "insight",
    ]
    assert "analyzer" in desc["critical_steps"]
    assert "cleaner" in desc["critical_steps"]
    assert "error_recovery" in desc


@pytest.mark.asyncio
async def test_full_pipeline_run() -> None:
    assert SAMPLE_CSV.exists()
    pipeline = create_analysis_pipeline()
    initial = create_initial_state(
        dataset_id="test-dataset",
        file_path=str(SAMPLE_CSV),
        original_filename="mixed_dataset.csv",
        use_gemini=False,
        max_retries=1,
    )

    final = await pipeline.run(initial)

    assert final["status"] == "completed"
    assert final["analysis_result"] is not None
    assert final["cleaning_result"] is not None
    assert final["eda_result"] is not None
    assert final["visualization_result"] is not None
    assert final["insight_result"] is not None

    steps_logged = {entry["step"] for entry in final["execution_log"]}
    assert "analyzer" in steps_logged
    assert "insight" in steps_logged
    assert all("timestamp" in entry for entry in final["execution_log"])


@pytest.mark.asyncio
async def test_non_critical_step_skipped_on_failure() -> None:
    """EDA failure should skip and still complete the pipeline."""

    class FailingEdaPipeline(AnalysisPipelineGraph):
        def _run_eda(self, state):  # type: ignore[no-untyped-def]
            raise RuntimeError("Simulated EDA failure")

    pipeline = FailingEdaPipeline()
    initial = create_initial_state(
        dataset_id="skip-test",
        file_path=str(SAMPLE_CSV),
        original_filename="mixed_dataset.csv",
        use_gemini=False,
        max_retries=0,
    )

    final = await pipeline.run(initial)

    assert final["status"] == "completed"
    assert "eda" in final["failed_steps"]
    assert final["eda_result"] is None
    assert final["visualization_result"] is not None
    assert final["insight_result"] is not None

    eda_logs = [e for e in final["execution_log"] if e["step"] == "eda"]
    statuses = {e["status"] for e in eda_logs}
    assert "failed" in statuses
    assert "skipped" in statuses
