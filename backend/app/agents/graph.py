"""
LangGraph orchestration layer for the data analysis pipeline.

Workflow:
  START → analyzer → cleaner → eda → visualization → insight → END

Features:
  - Shared AgentState across all nodes
  - Per-step retry with configurable max_retries
  - Graceful skip of non-critical steps after retry exhaustion
  - Structured execution logging on every transition
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
from langgraph.graph import END, START, StateGraph

from app.agents.cleaning_agent import DataCleaningAgent
from app.agents.eda_agent import EDAAgent
from app.agents.insight_agent import InsightAgent
from app.agents.state import AgentState, ExecutionLogEntry, create_initial_state
from app.agents.visualization_agent import VisualizationAgent
from app.core.config import get_settings
from app.schemas.chart import VisualizationResponse
from app.schemas.eda import (
    CategorySummaries,
    CorrelationAnalysis,
    DescriptiveStatistics,
    DistributionAnalysis,
    EDAResponse,
    TrendSummaries,
)
from app.services.analyzer import DatasetAnalyzer
from app.utils.data_utils import load_dataframe
from app.utils.file_utils import get_file_extension

logger = logging.getLogger(__name__)

# Steps that must succeed — pipeline stops if they fail after retries
_CRITICAL_STEPS = frozenset({"analyzer", "cleaner"})

# Linear pipeline order
_PIPELINE_ORDER: list[str] = [
    "analyzer",
    "cleaner",
    "eda",
    "visualization",
    "insight",
]

_NEXT_STEP: dict[str, str] = {
    "analyzer": "cleaner",
    "cleaner": "eda",
    "eda": "visualization",
    "visualization": "insight",
    "insight": "completed",
}


class AnalysisPipelineGraph:
    """Wraps LangGraph compilation and pipeline execution."""

    def __init__(self) -> None:
        self._analyzer = DatasetAnalyzer()
        self._cleaner = DataCleaningAgent()
        self._eda = EDAAgent()
        self._visualizer = VisualizationAgent()
        self._insight = InsightAgent()
        self._settings = get_settings()
        self._graph = self._build_graph()

    def _build_graph(self) -> Any:
        """Compile the LangGraph StateGraph."""
        workflow: StateGraph = StateGraph(AgentState)

        workflow.add_node("analyzer", self._analyzer_node)
        workflow.add_node("cleaner", self._cleaner_node)
        workflow.add_node("eda", self._eda_node)
        workflow.add_node("visualization", self._visualization_node)
        workflow.add_node("insight", self._insight_node)

        workflow.add_edge(START, "analyzer")

        route_targets = _PIPELINE_ORDER + [END]
        for node_name in _PIPELINE_ORDER:
            workflow.add_conditional_edges(
                node_name,
                self._route_after_step,
                route_targets,
            )

        return workflow.compile()

    async def run(self, initial_state: AgentState) -> AgentState:
        """Execute the full pipeline asynchronously."""
        logger.info(
            "Pipeline started dataset_id=%s file=%s",
            initial_state.get("dataset_id"),
            initial_state.get("file_path"),
        )
        result: AgentState = await self._graph.ainvoke(initial_state)
        logger.info(
            "Pipeline finished dataset_id=%s status=%s failed_steps=%s",
            result.get("dataset_id"),
            result.get("status"),
            result.get("failed_steps"),
        )
        return result

    def _route_after_step(self, state: AgentState) -> str:
        """Conditional router — retry, advance, or END on failure."""
        if state.get("status") == "failed":
            return END

        current = str(state.get("current_step", "completed"))
        if current == "completed":
            return END

        step_retries = state.get("step_retries") or {}
        max_retries = state.get("max_retries", 2)

        if state.get("error") and current in _PIPELINE_ORDER:
            retries = step_retries.get(current, 0)
            if 0 < retries <= max_retries:
                return current

        next_step = _NEXT_STEP.get(current)
        if next_step is None or next_step == "completed":
            return END
        return next_step

    # ── Node wrappers ───────────────────────────────────────────────────

    def _analyzer_node(self, state: AgentState) -> dict[str, Any]:
        return self._execute_step(
            state,
            step="analyzer",
            critical=True,
            action=self._run_analyzer,
        )

    def _cleaner_node(self, state: AgentState) -> dict[str, Any]:
        return self._execute_step(
            state,
            step="cleaner",
            critical=True,
            action=self._run_cleaner,
        )

    def _eda_node(self, state: AgentState) -> dict[str, Any]:
        return self._execute_step(
            state,
            step="eda",
            critical=False,
            action=self._run_eda,
        )

    def _visualization_node(self, state: AgentState) -> dict[str, Any]:
        return self._execute_step(
            state,
            step="visualization",
            critical=False,
            action=self._run_visualization,
        )

    def _insight_node(self, state: AgentState) -> dict[str, Any]:
        return self._execute_step(
            state,
            step="insight",
            critical=False,
            action=self._run_insight,
        )

    def _execute_step(
        self,
        state: AgentState,
        *,
        step: str,
        critical: bool,
        action: Callable[[AgentState], dict[str, Any]],
    ) -> dict[str, Any]:
        """Run a step with retries, logging, and error recovery."""
        max_retries = state.get("max_retries", 2)
        step_retries = dict(state.get("step_retries") or {})
        attempt = step_retries.get(step, 0) + 1

        start = time.perf_counter()
        log_start = self._log_entry(
            step=step,
            status="started",
            message=f"Starting {step} agent (attempt {attempt})",
            attempt=attempt,
        )

        try:
            result = action(state)
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            log_success = self._log_entry(
                step=step,
                status="success",
                message=f"{step} agent completed successfully",
                attempt=attempt,
                duration_ms=duration_ms,
            )
            step_retries[step] = 0
            pipeline_status: str = "running"
            if step == "insight":
                pipeline_status = "completed"

            return {
                **result,
                "current_step": step,
                "status": pipeline_status,
                "error": None,
                "step_retries": step_retries,
                "execution_log": [log_start, log_success],
            }
        except Exception as exc:
            duration_ms = round((time.perf_counter() - start) * 1000, 2)
            logger.exception("Pipeline step %s failed attempt=%d", step, attempt)

            if attempt <= max_retries:
                retry_log = self._log_entry(
                    step=step,
                    status="retry",
                    message=f"{step} failed: {exc}. Retrying…",
                    attempt=attempt,
                    duration_ms=duration_ms,
                )
                step_retries[step] = attempt
                return {
                    "current_step": step,
                    "status": "running",
                    "error": str(exc),
                    "step_retries": step_retries,
                    "execution_log": [log_start, retry_log],
                }

            fail_log = self._log_entry(
                step=step,
                status="failed",
                message=f"{step} failed after {attempt} attempts: {exc}",
                attempt=attempt,
                duration_ms=duration_ms,
            )

            if critical or step in _CRITICAL_STEPS:
                return {
                    "current_step": step,
                    "status": "failed",
                    "error": str(exc),
                    "step_retries": step_retries,
                    "failed_steps": [step],
                    "execution_log": [log_start, fail_log],
                }

            skip_log = self._log_entry(
                step=step,
                status="skipped",
                message=f"Skipping {step} and continuing pipeline",
                attempt=attempt,
                duration_ms=duration_ms,
            )
            return {
                "current_step": step,
                "status": "running",
                "error": None,
                "step_retries": step_retries,
                "failed_steps": [step],
                "execution_log": [log_start, fail_log, skip_log],
            }

    # ── Agent actions ─────────────────────────────────────────────────────

    def _run_analyzer(self, state: AgentState) -> dict[str, Any]:
        dataframe = self._load_dataframe(state)
        dataset_id = state["dataset_id"]
        result = self._analyzer.analyze(dataframe, dataset_id)
        return {"analysis_result": result.model_dump(mode="json")}

    def _run_cleaner(self, state: AgentState) -> dict[str, Any]:
        dataframe = self._load_dataframe(state)
        dataset_id = state["dataset_id"]
        cleaned_dir = self._settings.upload_dir / "cleaned"
        _, result = self._cleaner.clean_and_save(dataframe, dataset_id, cleaned_dir)
        return {
            "cleaning_result": result.model_dump(mode="json"),
            "cleaned_file_path": result.cleaned_file_path,
        }

    def _run_eda(self, state: AgentState) -> dict[str, Any]:
        dataframe = self._load_dataframe(state)
        dataset_id = state["dataset_id"]
        result = self._eda.analyze(dataframe, dataset_id)
        return {"eda_result": result.model_dump(mode="json")}

    def _run_visualization(self, state: AgentState) -> dict[str, Any]:
        dataframe = self._load_dataframe(state)
        dataset_id = state["dataset_id"]
        eda_dict = state.get("eda_result")
        eda_result = EDAResponse.model_validate(eda_dict) if eda_dict else None
        output_dir = self._settings.upload_dir / "charts" / dataset_id
        result = self._visualizer.generate(
            dataframe,
            dataset_id,
            output_dir,
            eda_result,
        )
        return {"visualization_result": result.model_dump(mode="json")}

    def _run_insight(self, state: AgentState) -> dict[str, Any]:
        import asyncio

        dataset_id = state["dataset_id"]
        eda_dict = state.get("eda_result")
        viz_dict = state.get("visualization_result")

        eda_result = (
            EDAResponse.model_validate(eda_dict)
            if eda_dict
            else None
        )
        visualization_result = (
            VisualizationResponse.model_validate(viz_dict)
            if viz_dict
            else VisualizationResponse(dataset_id=dataset_id, chart_count=0, charts=[])
        )

        dataset_summary = {
            "filename": state.get("original_filename"),
            "analysis": state.get("analysis_result"),
            "cleaning": state.get("cleaning_result"),
        }

        use_gemini = state.get("use_gemini", True) and bool(self._settings.gemini_api_key)

        if eda_result is None:
            eda_result = EDAResponse(
                dataset_id=dataset_id,
                row_count=0,
                column_count=0,
                descriptive_statistics=DescriptiveStatistics(),
                correlation_analysis=CorrelationAnalysis(),
                distribution_analysis=DistributionAnalysis(),
                category_summaries=CategorySummaries(),
                trend_summaries=TrendSummaries(),
            )
            result = self._insight.generate_fallback(
                dataset_id=dataset_id,
                eda_result=eda_result,
            )
        elif use_gemini:
            result = asyncio.run(
                self._insight.generate(
                    dataset_id=dataset_id,
                    dataset_summary=dataset_summary,
                    eda_result=eda_result,
                    visualization_result=visualization_result,
                )
            )
        else:
            result = self._insight.generate_fallback(
                dataset_id=dataset_id,
                eda_result=eda_result,
            )

        return {"insight_result": result.model_dump(mode="json")}

    def _load_dataframe(self, state: AgentState) -> pd.DataFrame:
        cleaned_path = state.get("cleaned_file_path")
        if cleaned_path and Path(cleaned_path).exists():
            return load_dataframe(Path(cleaned_path), "csv")

        file_path = Path(state["file_path"])
        extension = get_file_extension(state.get("original_filename", file_path.name))
        return load_dataframe(file_path, extension)

    @staticmethod
    def _log_entry(
        *,
        step: str,
        status: str,
        message: str,
        attempt: int,
        duration_ms: float | None = None,
    ) -> ExecutionLogEntry:
        entry: ExecutionLogEntry = {
            "step": step,
            "status": status,  # type: ignore[typeddict-item]
            "message": message,
            "attempt": attempt,
            "timestamp": datetime.now(UTC).isoformat(),
        }
        if duration_ms is not None:
            entry["duration_ms"] = duration_ms
        return entry


def create_analysis_pipeline() -> AnalysisPipelineGraph:
    """Factory — returns a compiled pipeline graph runner."""
    return AnalysisPipelineGraph()


def get_pipeline_workflow_description() -> dict[str, Any]:
    """Return a JSON-serializable description of the graph workflow."""
    return {
        "name": "Agentic Data Analysis Pipeline",
        "nodes": _PIPELINE_ORDER,
        "edges": [
            {"from": "START", "to": "analyzer"},
            *[
                {"from": step, "to": _NEXT_STEP[step]}
                for step in _PIPELINE_ORDER
                if step in _NEXT_STEP
            ],
            {"from": "insight", "to": "END"},
        ],
        "critical_steps": sorted(_CRITICAL_STEPS),
        "error_recovery": {
            "max_retries": "Configurable per run (default 2)",
            "critical_failure": "Stops pipeline (analyzer, cleaner)",
            "non_critical_failure": "Logs, skips step, continues (eda, visualization, insight)",
        },
    }
