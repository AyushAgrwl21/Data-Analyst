"""Visualization orchestration service."""

import asyncio
import logging
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.eda_agent import EDAAgent
from app.agents.visualization_agent import VisualizationAgent
from app.core.config import get_settings
from app.schemas.chart import VisualizationResponse
from app.utils.dataset_loader import get_dataset_or_raise, load_dataset_dataframe

logger = logging.getLogger(__name__)


class VisualizationService:
    """Loads datasets and generates Plotly HTML charts."""

    def __init__(self) -> None:
        self._agent = VisualizationAgent()
        self._eda_agent = EDAAgent()
        self._settings = get_settings()

    @property
    def charts_dir(self) -> Path:
        return self._settings.upload_dir / "charts"

    async def generate(
        self,
        session: AsyncSession,
        dataset_id: str,
    ) -> VisualizationResponse:
        """Generate visualizations for a dataset."""
        dataset = await get_dataset_or_raise(session, dataset_id)
        logger.info("Visualization service running for dataset_id=%s", dataset_id)

        dataframe = await asyncio.to_thread(load_dataset_dataframe, dataset)
        eda_result = self._eda_agent.analyze(dataframe, dataset_id)
        output_dir = self.charts_dir / dataset_id

        return await asyncio.to_thread(
            self._agent.generate,
            dataframe,
            dataset_id,
            output_dir,
            eda_result,
        )
