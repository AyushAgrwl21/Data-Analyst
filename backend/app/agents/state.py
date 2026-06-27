"""
LangGraph shared agent state.

All pipeline nodes read from and write to this TypedDict.
List fields use ``operator.add`` so nodes can append logs without overwriting.
"""

from __future__ import annotations

import operator
from typing import Annotated, Any, Literal, TypedDict

PipelineStatus = Literal["pending", "running", "completed", "failed"]
PipelineStep = Literal[
    "analyzer",
    "cleaner",
    "eda",
    "visualization",
    "insight",
    "completed",
]


class ExecutionLogEntry(TypedDict, total=False):
    """Single execution log record appended by pipeline nodes."""

    step: str
    status: Literal["started", "success", "retry", "skipped", "failed"]
    message: str
    attempt: int
    duration_ms: float | None
    timestamp: str


class AgentState(TypedDict, total=False):
    """
    Shared state passed between LangGraph nodes.

    Store JSON-serializable dicts for agent outputs — not raw DataFrames.
    """

    # ── Identity ──────────────────────────────────────────────────────────
    dataset_id: str
    file_path: str
    original_filename: str

    # ── Control flow ──────────────────────────────────────────────────────
    current_step: PipelineStep | str
    status: PipelineStatus
    error: str | None
    max_retries: int

    # ── Working paths ─────────────────────────────────────────────────────
    cleaned_file_path: str | None

    # ── Agent outputs (JSON dicts from Pydantic model_dump) ───────────────
    analysis_result: dict[str, Any] | None
    cleaning_result: dict[str, Any] | None
    eda_result: dict[str, Any] | None
    visualization_result: dict[str, Any] | None
    insight_result: dict[str, Any] | None

    # ── Observability ─────────────────────────────────────────────────────
    execution_log: Annotated[list[ExecutionLogEntry], operator.add]
    failed_steps: Annotated[list[str], operator.add]
    step_retries: dict[str, int]

    # ── Insight options ───────────────────────────────────────────────────
    use_gemini: bool


def create_initial_state(
    *,
    dataset_id: str,
    file_path: str,
    original_filename: str,
    use_gemini: bool = True,
    max_retries: int = 2,
) -> AgentState:
    """Build the initial state for a new pipeline run."""
    return AgentState(
        dataset_id=dataset_id,
        file_path=file_path,
        original_filename=original_filename,
        current_step="analyzer",
        status="running",
        error=None,
        max_retries=max_retries,
        cleaned_file_path=None,
        analysis_result=None,
        cleaning_result=None,
        eda_result=None,
        visualization_result=None,
        insight_result=None,
        execution_log=[],
        failed_steps=[],
        step_retries={},
        use_gemini=use_gemini,
    )
