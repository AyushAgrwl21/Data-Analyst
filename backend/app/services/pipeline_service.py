"""LangGraph pipeline orchestration service."""

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.graph import AnalysisPipelineGraph, create_analysis_pipeline
from app.agents.state import create_initial_state
from app.models.dataset import Dataset
from app.schemas.pipeline import PipelineResponse
from app.utils.dataset_loader import get_dataset_or_raise

logger = logging.getLogger(__name__)


class PipelineService:
    """Triggers the LangGraph analysis pipeline for a dataset."""

    def __init__(self, pipeline: AnalysisPipelineGraph | None = None) -> None:
        self._pipeline = pipeline or create_analysis_pipeline()

    async def run_pipeline(
        self,
        session: AsyncSession,
        dataset_id: str,
        *,
        use_gemini: bool = True,
        max_retries: int = 2,
    ) -> PipelineResponse:
        """Run the full agent pipeline for a dataset."""
        dataset = await get_dataset_or_raise(session, dataset_id)

        initial_state = create_initial_state(
            dataset_id=dataset.id,
            file_path=dataset.file_path,
            original_filename=dataset.original_filename,
            use_gemini=use_gemini,
            max_retries=max_retries,
        )

        dataset.status = "processing"
        await session.flush()

        final_state = await self._pipeline.run(initial_state)

        await self._sync_dataset_status(session, dataset, final_state)

        return PipelineResponse(
            dataset_id=dataset_id,
            status=str(final_state.get("status", "failed")),
            error=final_state.get("error"),
            failed_steps=list(final_state.get("failed_steps") or []),
            execution_log=list(final_state.get("execution_log") or []),
            analysis_result=final_state.get("analysis_result"),
            cleaning_result=final_state.get("cleaning_result"),
            eda_result=final_state.get("eda_result"),
            visualization_result=final_state.get("visualization_result"),
            insight_result=final_state.get("insight_result"),
        )

    async def _sync_dataset_status(
        self,
        session: AsyncSession,
        dataset: Dataset,
        final_state: dict,
    ) -> None:
        """Update dataset row from pipeline results."""
        status = final_state.get("status")
        if status == "completed":
            dataset.status = "analysed"
        elif status == "failed":
            dataset.status = "error"
        else:
            dataset.status = "processing"

        analysis = final_state.get("analysis_result") or {}
        if "row_count" in analysis:
            dataset.row_count = analysis["row_count"]
        if "column_count" in analysis:
            dataset.column_count = analysis["column_count"]

        await session.flush()
