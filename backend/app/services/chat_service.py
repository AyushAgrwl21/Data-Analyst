"""Chat With Data orchestration service."""

import asyncio
import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.chat_agent import ChatWithDataAgent
from app.schemas.chat import ChatQueryResponse
from app.utils.dataset_loader import get_dataset_or_raise, load_dataset_dataframe

logger = logging.getLogger(__name__)


class ChatService:
    """Loads datasets and answers natural-language questions."""

    def __init__(self) -> None:
        self._agent = ChatWithDataAgent()

    async def ask(
        self,
        session: AsyncSession,
        dataset_id: str,
        question: str,
        *,
        use_gemini: bool = False,
    ) -> ChatQueryResponse:
        """Run a chat query against a dataset."""
        dataset = await get_dataset_or_raise(session, dataset_id)
        logger.info("Chat service question=%r dataset_id=%s", question, dataset_id)

        dataframe = await asyncio.to_thread(load_dataset_dataframe, dataset)
        return await self._agent.query(
            dataframe=dataframe,
            dataset_id=dataset_id,
            question=question,
            use_gemini=use_gemini,
        )

    async def suggest_questions(
        self,
        session: AsyncSession,
        dataset_id: str,
    ) -> list[str]:
        """Return example questions tailored to the dataset columns."""
        dataset = await get_dataset_or_raise(session, dataset_id)
        dataframe = await asyncio.to_thread(load_dataset_dataframe, dataset)
        return self._agent._interpreter.suggest_questions(dataframe)
