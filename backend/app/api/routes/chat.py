"""Chat With Data API routes."""

import logging

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.chat import ChatQueryRequest, ChatQueryResponse
from app.services.chat_service import ChatService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Chat"])

_chat_service = ChatService()


@router.post(
    "/datasets/{file_id}/chat",
    response_model=ChatQueryResponse,
    summary="Ask a natural-language question about a dataset",
)
async def chat_with_data(
    file_id: str,
    body: ChatQueryRequest,
    use_gemini: bool = Query(default=False, description="Use Gemini for intent planning"),
    session: AsyncSession = Depends(get_db),
) -> ChatQueryResponse:
    logger.info("Chat request file_id=%s question=%r", file_id, body.question)
    return await _chat_service.ask(
        session,
        file_id,
        body.question,
        use_gemini=use_gemini,
    )


@router.get(
    "/datasets/{file_id}/chat/suggestions",
    response_model=list[str],
    summary="Get example questions for a dataset",
)
async def chat_suggestions(
    file_id: str,
    session: AsyncSession = Depends(get_db),
) -> list[str]:
    """Return tailored example questions based on dataset columns."""
    return await _chat_service.suggest_questions(session, file_id)
