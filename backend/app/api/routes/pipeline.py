"""LangGraph pipeline API routes."""

import logging

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.graph import get_pipeline_workflow_description
from app.core.database import get_db
from app.schemas.pipeline import PipelineResponse
from app.services.pipeline_service import PipelineService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Pipeline"])

_pipeline_service = PipelineService()


@router.get("/pipeline/workflow", summary="Describe the LangGraph pipeline workflow")
async def get_workflow() -> dict:
    """Return a JSON description of the agent pipeline graph."""
    return get_pipeline_workflow_description()


@router.post(
    "/datasets/{file_id}/pipeline",
    response_model=PipelineResponse,
    summary="Run the full LangGraph analysis pipeline",
)
async def run_pipeline(
    file_id: str,
    use_gemini: bool = Query(default=False, description="Use Gemini for insight agent"),
    max_retries: int = Query(default=2, ge=0, le=5),
    session: AsyncSession = Depends(get_db),
) -> PipelineResponse:
    """
    Orchestrate all agents in sequence:
    Analyzer → Cleaner → EDA → Visualization → Insight
    """
    logger.info(
        "Pipeline request file_id=%s use_gemini=%s max_retries=%d",
        file_id,
        use_gemini,
        max_retries,
    )
    return await _pipeline_service.run_pipeline(
        session,
        file_id,
        use_gemini=use_gemini,
        max_retries=max_retries,
    )
