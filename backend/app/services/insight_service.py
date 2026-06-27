"""Insight orchestration service."""

import asyncio
import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.eda_agent import EDAAgent
from app.agents.insight_agent import InsightAgent
from app.agents.visualization_agent import VisualizationAgent
from app.core.config import get_settings
from app.schemas.insights import InsightResponse
from app.services.llm_service import LLMService
from app.utils.dataset_loader import get_dataset_or_raise, load_dataset_dataframe

logger = logging.getLogger(__name__)


class InsightService:
    """Orchestrates EDA, visualization metadata, and Gemini insight generation."""

    def __init__(self) -> None:
        self._eda_agent = EDAAgent()
        self._visualization_agent = VisualizationAgent()
        self._insight_agent = InsightAgent()
        self._settings = get_settings()

    async def generate(
        self,
        session: AsyncSession,
        dataset_id: str,
        *,
        use_gemini: bool = True,
    ) -> InsightResponse:
        """Generate insights for a dataset."""
        dataset = await get_dataset_or_raise(session, dataset_id)
        logger.info("Insight service running for dataset_id=%s", dataset_id)

        dataframe = await asyncio.to_thread(load_dataset_dataframe, dataset)
        eda_result = self._eda_agent.analyze(dataframe, dataset_id)

        charts_dir = self._settings.upload_dir / "charts" / dataset_id
        visualization_result = await asyncio.to_thread(
            self._visualization_agent.generate,
            dataframe,
            dataset_id,
            charts_dir,
            eda_result,
        )

        dataset_summary = {
            "filename": dataset.original_filename,
            "row_count": dataset.row_count,
            "column_count": dataset.column_count,
            "status": dataset.status,
            "file_size": dataset.file_size,
        }

        if use_gemini and self._settings.gemini_api_key:
            return await self._insight_agent.generate(
                dataset_id=dataset_id,
                dataset_summary=dataset_summary,
                eda_result=eda_result,
                visualization_result=visualization_result,
            )

        return self._insight_agent.generate_fallback(
            dataset_id=dataset_id,
            eda_result=eda_result,
        )
