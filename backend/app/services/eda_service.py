"""EDA orchestration service."""

import asyncio
import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.eda_agent import EDAAgent
from app.schemas.eda import EDAResponse
from app.utils.dataset_loader import get_dataset_or_raise, load_dataset_dataframe

logger = logging.getLogger(__name__)


class EDAService:
    """Loads datasets and runs exploratory data analysis."""

    def __init__(self) -> None:
        self._agent = EDAAgent()

    async def analyze(self, session: AsyncSession, dataset_id: str) -> EDAResponse:
        """Run EDA for a dataset and return structured JSON."""
        dataset = await get_dataset_or_raise(session, dataset_id)
        logger.info("EDA service running for dataset_id=%s", dataset_id)

        dataframe = await asyncio.to_thread(load_dataset_dataframe, dataset)
        return self._agent.analyze(dataframe, dataset_id)
