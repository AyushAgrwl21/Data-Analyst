"""Report generation orchestration service."""

import asyncio
import logging
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.eda_agent import EDAAgent
from app.agents.insight_agent import InsightAgent
from app.agents.report_generator import ReportGenerator
from app.agents.visualization_agent import VisualizationAgent
from app.core.config import get_settings
from app.core.exceptions import DataProcessingError
from app.models.dataset import Dataset
from app.schemas.analysis import DatasetAnalysisResponse
from app.schemas.chart import VisualizationResponse
from app.schemas.cleaning import CleaningResult
from app.schemas.eda import EDAResponse
from app.schemas.insights import InsightResponse
from app.schemas.report import ReportResponse
from app.services.analyzer import DatasetAnalyzer
from app.services.cleaning_service import CleaningService
from app.utils.data_utils import load_dataframe
from app.utils.dataset_loader import get_dataset_or_raise, load_dataset_dataframe

logger = logging.getLogger(__name__)


class ReportService:
    """Runs analysis agents and generates PDF/HTML reports."""

    def __init__(self) -> None:
        self._analyzer = DatasetAnalyzer()
        self._cleaning_service = CleaningService()
        self._eda = EDAAgent()
        self._visualizer = VisualizationAgent()
        self._insight = InsightAgent()
        self._generator = ReportGenerator()
        self._settings = get_settings()

    async def generate_report(
        self,
        session: AsyncSession,
        dataset_id: str,
        *,
        use_gemini: bool = False,
    ) -> ReportResponse:
        """Run the full analysis stack and produce report artifacts."""
        dataset = await get_dataset_or_raise(session, dataset_id)
        logger.info("Report service starting for dataset_id=%s", dataset_id)

        try:
            analysis, cleaning, cleaned_df, eda, visualizations = await asyncio.to_thread(
                self._prepare_artifacts,
                dataset,
                dataset_id,
            )

            dataset_summary = {
                "filename": dataset.original_filename,
                "analysis": analysis.model_dump(mode="json"),
                "cleaning": cleaning.model_dump(mode="json"),
            }

            if use_gemini and self._settings.gemini_api_key:
                insights = await self._insight.generate(
                    dataset_id=dataset_id,
                    dataset_summary=dataset_summary,
                    eda_result=eda,
                    visualization_result=visualizations,
                )
            else:
                insights = await asyncio.to_thread(
                    self._insight.generate_fallback,
                    dataset_id=dataset_id,
                    eda_result=eda,
                )

            return await asyncio.to_thread(
                self._generator.generate,
                dataset_id=dataset_id,
                original_filename=dataset.original_filename,
                analysis=analysis,
                cleaning=cleaning,
                eda=eda,
                visualizations=visualizations,
                insights=insights,
            )
        except DataProcessingError:
            raise
        except Exception as exc:
            raise DataProcessingError(
                "Report generation failed",
                detail=str(exc),
            ) from exc

    def _prepare_artifacts(
        self,
        dataset: Dataset,
        dataset_id: str,
    ) -> tuple[
        DatasetAnalysisResponse,
        CleaningResult,
        object,
        EDAResponse,
        VisualizationResponse,
    ]:
        """CPU-bound analysis steps — runs in a worker thread."""
        import pandas as pd

        cleaned_path = self._settings.upload_dir / "cleaned" / f"cleaned_{dataset_id}.csv"
        dataframe = load_dataset_dataframe(dataset)
        analysis = self._analyzer.analyze(dataframe, dataset_id)

        if cleaned_path.is_file():
            logger.info(
                "Reusing cleaned dataset for report dataset_id=%s path=%s",
                dataset_id,
                cleaned_path,
            )
            cleaned_df: pd.DataFrame = load_dataframe(cleaned_path, "csv")
            _, cleaning = self._cleaning_service.clean_dataframe(cleaned_df, dataset_id)
        else:
            logger.info(
                "No cleaned file found — cleaning from original upload dataset_id=%s",
                dataset_id,
            )
            file_path = Path(dataset.file_path)
            extension = file_path.suffix.lstrip(".").lower() or "csv"
            raw_df = load_dataframe(file_path, extension)
            cleaned_df, cleaning = self._cleaning_service.clean_and_save_dataframe(
                raw_df,
                dataset_id,
            )

        eda = self._eda.analyze(cleaned_df, dataset_id)

        chart_dir = self._settings.upload_dir / "charts" / dataset_id
        visualizations = self._visualizer.generate(
            cleaned_df,
            dataset_id,
            chart_dir,
            eda,
        )

        return analysis, cleaning, cleaned_df, eda, visualizations
