"""Unit tests for ReportGenerator."""

from pathlib import Path

import pandas as pd
import pytest

from app.agents.eda_agent import EDAAgent
from app.agents.insight_agent import InsightAgent
from app.agents.report_generator import ReportGenerator
from app.agents.visualization_agent import VisualizationAgent
from app.core.config import get_settings
from app.services.analyzer import DatasetAnalyzer
from app.agents.cleaning_agent import DataCleaningAgent

FIXTURES_DIR = Path(__file__).parent / "fixtures"
SAMPLE_CSV = FIXTURES_DIR / "mixed_dataset.csv"


@pytest.fixture
def sample_dataframe() -> pd.DataFrame:
    return pd.read_csv(SAMPLE_CSV)


@pytest.fixture
def report_generator(tmp_path: Path) -> ReportGenerator:
    templates = Path(__file__).resolve().parents[1] / "app" / "reports" / "templates"
    generator = ReportGenerator(templates_dir=templates)
    settings = get_settings()
    original_reports = settings.reports_dir
    settings.reports_dir = tmp_path / "reports"
    settings.reports_dir.mkdir(parents=True, exist_ok=True)
    generator._settings = settings
    yield generator
    settings.reports_dir = original_reports


def test_generates_html_and_pdf(
    report_generator: ReportGenerator,
    sample_dataframe: pd.DataFrame,
    tmp_path: Path,
) -> None:
    dataset_id = "report-unit-test"
    analyzer = DatasetAnalyzer()
    cleaner = DataCleaningAgent()
    eda_agent = EDAAgent()
    visualizer = VisualizationAgent()
    insight_agent = InsightAgent()

    analysis = analyzer.analyze(sample_dataframe, dataset_id)
    cleaned_dir = tmp_path / "cleaned"
    cleaned_dir.mkdir()
    _, cleaning = cleaner.clean_and_save(sample_dataframe, dataset_id, cleaned_dir)
    eda = eda_agent.analyze(sample_dataframe, dataset_id)
    charts_dir = tmp_path / "charts" / dataset_id
    visualizations = visualizer.generate(sample_dataframe, dataset_id, charts_dir, eda)
    insights = insight_agent.generate_fallback(dataset_id=dataset_id, eda_result=eda)

    result = report_generator.generate(
        dataset_id=dataset_id,
        original_filename="mixed_dataset.csv",
        analysis=analysis,
        cleaning=cleaning,
        eda=eda,
        visualizations=visualizations,
        insights=insights,
    )

    html_path = Path(result.html_path)
    pdf_path = Path(result.pdf_path)

    assert html_path.exists()
    assert pdf_path.exists()
    assert result.file_size_bytes_html > 0
    assert result.file_size_bytes_pdf > 0

    html_content = html_path.read_text(encoding="utf-8")
    assert "Executive Summary" in html_content
    assert "Dataset Overview" in html_content
    assert "Data Quality" in html_content
    assert "EDA Results" in html_content
    assert "Visualizations" in html_content
    assert "Insights" in html_content
    assert "Recommendations" in html_content


def test_executive_summary_includes_quality_score(
    report_generator: ReportGenerator,
    sample_dataframe: pd.DataFrame,
    tmp_path: Path,
) -> None:
    dataset_id = "summary-test"
    analyzer = DatasetAnalyzer()
    cleaner = DataCleaningAgent()
    eda_agent = EDAAgent()
    visualizer = VisualizationAgent()
    insight_agent = InsightAgent()

    analysis = analyzer.analyze(sample_dataframe, dataset_id)
    cleaned_dir = tmp_path / "cleaned"
    cleaned_dir.mkdir()
    _, cleaning = cleaner.clean_and_save(sample_dataframe, dataset_id, cleaned_dir)
    eda = eda_agent.analyze(sample_dataframe, dataset_id)
    charts_dir = tmp_path / "charts" / dataset_id
    visualizations = visualizer.generate(sample_dataframe, dataset_id, charts_dir, eda)
    insights = insight_agent.generate_fallback(dataset_id=dataset_id, eda_result=eda)

    context = report_generator._build_context(
        dataset_id=dataset_id,
        original_filename="mixed_dataset.csv",
        analysis=analysis,
        cleaning=cleaning,
        eda=eda,
        visualizations=visualizations,
        insights=insights,
    )

    assert "quality score" in context.executive_summary.lower() or str(
        int(cleaning.quality_score)
    ) in context.executive_summary
