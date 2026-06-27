"""
Report generator — produces PDF (ReportLab) and HTML (Jinja2) analysis reports.

Sections:
  Executive Summary · Dataset Overview · Data Quality · EDA Results
  Visualizations · Insights · Recommendations
"""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.core.config import get_settings
from app.core.exceptions import ReportGenerationError
from app.schemas.analysis import DatasetAnalysisResponse
from app.schemas.chart import VisualizationResponse
from app.schemas.cleaning import CleaningResult
from app.schemas.eda import EDAResponse
from app.schemas.insights import InsightResponse
from app.schemas.report import ReportContext, ReportResponse

logger = logging.getLogger(__name__)

_TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "reports" / "templates"


class ReportGenerator:
    """Builds HTML and PDF reports from structured analysis artifacts."""

    def __init__(self, templates_dir: Path | None = None) -> None:
        self._settings = get_settings()
        template_path = templates_dir or _TEMPLATES_DIR
        self._jinja = Environment(
            loader=FileSystemLoader(str(template_path)),
            autoescape=select_autoescape(["html", "xml"]),
        )

    def generate(
        self,
        *,
        dataset_id: str,
        original_filename: str,
        analysis: DatasetAnalysisResponse,
        cleaning: CleaningResult,
        eda: EDAResponse,
        visualizations: VisualizationResponse,
        insights: InsightResponse,
    ) -> ReportResponse:
        """Render HTML and PDF reports and return file paths."""
        context = self._build_context(
            dataset_id=dataset_id,
            original_filename=original_filename,
            analysis=analysis,
            cleaning=cleaning,
            eda=eda,
            visualizations=visualizations,
            insights=insights,
        )

        output_dir = self._settings.reports_dir / dataset_id
        output_dir.mkdir(parents=True, exist_ok=True)

        html_path = output_dir / f"report_{dataset_id}.html"
        pdf_path = output_dir / f"report_{dataset_id}.pdf"

        try:
            self._render_html(context, html_path)
            self._render_pdf(context, pdf_path)
        except Exception as exc:
            raise ReportGenerationError(
                "Report generation failed",
                detail=str(exc),
            ) from exc

        html_size = html_path.stat().st_size
        pdf_size = pdf_path.stat().st_size

        logger.info(
            "Report generated dataset_id=%s html=%s pdf=%s",
            dataset_id,
            html_path,
            pdf_path,
        )

        return ReportResponse(
            dataset_id=dataset_id,
            html_path=str(html_path),
            pdf_path=str(pdf_path),
            file_size_bytes_html=html_size,
            file_size_bytes_pdf=pdf_size,
        )

    def _build_context(
        self,
        *,
        dataset_id: str,
        original_filename: str,
        analysis: DatasetAnalysisResponse,
        cleaning: CleaningResult,
        eda: EDAResponse,
        visualizations: VisualizationResponse,
        insights: InsightResponse,
    ) -> ReportContext:
        executive_summary = self._build_executive_summary(
            analysis, cleaning, eda, insights
        )

        return ReportContext(
            dataset_id=dataset_id,
            original_filename=original_filename,
            generated_at=datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"),
            executive_summary=executive_summary,
            dataset_overview={
                "row_count": analysis.row_count,
                "column_count": analysis.column_count,
                "duplicate_row_count": analysis.duplicate_row_count,
                "memory_usage_bytes": analysis.memory_usage_bytes,
                "column_names": analysis.summary.column_names,
                "numerical_columns": analysis.summary.numerical_columns,
                "categorical_columns": analysis.summary.categorical_columns,
                "datetime_columns": analysis.summary.datetime_columns,
            },
            data_quality={
                "quality_score": cleaning.quality_score,
                "missing_values_before": cleaning.summary.missing_values_before,
                "missing_values_after": cleaning.summary.missing_values_after,
                "outliers_handled": cleaning.summary.outliers_handled,
                "duplicates_removed": cleaning.summary.duplicates_removed,
                "actions": [a.model_dump(mode="json") for a in cleaning.summary.actions],
            },
            eda_results={
                "numerical": [
                    s.model_dump(mode="json")
                    for s in eda.descriptive_statistics.numerical
                ],
                "categorical": [
                    s.model_dump(mode="json")
                    for s in eda.descriptive_statistics.categorical
                ],
                "strong_correlations": [
                    p.model_dump(mode="json")
                    for p in eda.correlation_analysis.strong_correlations
                ],
            },
            visualizations=[
                c.model_dump(mode="json") for c in visualizations.charts
            ],
            insights={
                "key_insights": [i.model_dump(mode="json") for i in insights.key_insights],
                "trends": [i.model_dump(mode="json") for i in insights.trends],
                "anomalies": [i.model_dump(mode="json") for i in insights.anomalies],
            },
            recommendations=[
                r.model_dump(mode="json") for r in insights.recommendations
            ],
        )

    @staticmethod
    def _build_executive_summary(
        analysis: DatasetAnalysisResponse,
        cleaning: CleaningResult,
        eda: EDAResponse,
        insights: InsightResponse,
    ) -> str:
        parts = [
            (
                f"This report covers the dataset '{analysis.dataset_id}' with "
                f"{analysis.row_count:,} rows and {analysis.column_count} columns."
            ),
            (
                f"Data quality score after cleaning: {cleaning.quality_score:.1f}/100. "
                f"{cleaning.summary.duplicates_removed} duplicate rows removed and "
                f"{cleaning.summary.outliers_handled} outliers handled."
            ),
            (
                f"Exploratory analysis identified "
                f"{len(eda.descriptive_statistics.numerical)} numerical and "
                f"{len(eda.descriptive_statistics.categorical)} categorical features."
            ),
        ]
        if insights.key_insights:
            parts.append(f"Top insight: {insights.key_insights[0].title}.")
        if insights.recommendations:
            parts.append(
                f"Primary recommendation: {insights.recommendations[0].title}."
            )
        return " ".join(parts)

    def _render_html(self, context: ReportContext, output_path: Path) -> None:
        template = self._jinja.get_template("report.html.j2")
        html = template.render(**context.model_dump(mode="json"))
        output_path.write_text(html, encoding="utf-8")

    def _render_pdf(self, context: ReportContext, output_path: Path) -> None:
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
            from reportlab.lib.units import cm
            from reportlab.platypus import (
                Paragraph,
                SimpleDocTemplate,
                Spacer,
                Table,
                TableStyle,
            )
        except ImportError as exc:
            raise ReportGenerationError(
                "ReportLab not installed",
                detail="Run: pip install reportlab",
            ) from exc

        doc = SimpleDocTemplate(
            str(output_path),
            pagesize=A4,
            rightMargin=2 * cm,
            leftMargin=2 * cm,
            topMargin=2 * cm,
            bottomMargin=2 * cm,
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "ReportTitle",
            parent=styles["Heading1"],
            fontSize=18,
            spaceAfter=12,
            textColor=colors.HexColor("#1e3a8a"),
        )
        heading_style = ParagraphStyle(
            "SectionHeading",
            parent=styles["Heading2"],
            fontSize=13,
            spaceBefore=16,
            spaceAfter=8,
            textColor=colors.HexColor("#2563eb"),
        )
        body_style = styles["BodyText"]

        story: list[Any] = []

        story.append(Paragraph("Data Analysis Report", title_style))
        story.append(
            Paragraph(
                f"<b>File:</b> {context.original_filename}<br/>"
                f"<b>Dataset ID:</b> {context.dataset_id}<br/>"
                f"<b>Generated:</b> {context.generated_at}",
                body_style,
            )
        )
        story.append(Spacer(1, 0.5 * cm))

        sections = [
            ("Executive Summary", context.executive_summary),
            ("Dataset Overview", self._overview_text(context.dataset_overview)),
            ("Data Quality", self._quality_text(context.data_quality)),
            ("EDA Results", self._eda_text(context.eda_results)),
            ("Visualizations", self._viz_text(context.visualizations)),
            ("Insights", self._insights_text(context.insights)),
            ("Recommendations", self._recommendations_text(context.recommendations)),
        ]

        for title, content in sections:
            story.append(Paragraph(title, heading_style))
            story.append(Paragraph(content.replace("\n", "<br/>"), body_style))
            story.append(Spacer(1, 0.3 * cm))

        numeric_rows = context.eda_results.get("numerical", [])
        if numeric_rows:
            story.append(Paragraph("Numerical Summary Table", heading_style))
            table_data = [["Column", "Mean", "Std", "Min", "Max"]]
            for row in numeric_rows[:8]:
                table_data.append([
                    str(row.get("column", "")),
                    self._fmt_num(row.get("mean")),
                    self._fmt_num(row.get("std")),
                    self._fmt_num(row.get("min")),
                    self._fmt_num(row.get("max")),
                ])
            table = Table(table_data, colWidths=[4 * cm, 2.5 * cm, 2.5 * cm, 2.5 * cm, 2.5 * cm])
            table.setStyle(
                TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ])
            )
            story.append(table)

        doc.build(story)

    @staticmethod
    def _fmt_num(value: Any) -> str:
        if value is None:
            return "—"
        try:
            return f"{float(value):,.2g}"
        except (TypeError, ValueError):
            return str(value)

    @staticmethod
    def _overview_text(overview: dict[str, Any]) -> str:
        return (
            f"Rows: {overview.get('row_count', 0):,}. "
            f"Columns: {overview.get('column_count', 0)}. "
            f"Duplicates: {overview.get('duplicate_row_count', 0)}. "
            f"Column names: {', '.join(overview.get('column_names', []))}."
        )

    @staticmethod
    def _quality_text(quality: dict[str, Any]) -> str:
        return (
            f"Quality score: {quality.get('quality_score', 0)}/100. "
            f"Missing values before cleaning: {quality.get('missing_values_before', 0)}. "
            f"After cleaning: {quality.get('missing_values_after', 0)}. "
            f"Outliers handled: {quality.get('outliers_handled', 0)}. "
            f"Duplicates removed: {quality.get('duplicates_removed', 0)}."
        )

    @staticmethod
    def _eda_text(eda: dict[str, Any]) -> str:
        numerical = eda.get("numerical", [])
        correlations = eda.get("strong_correlations", [])
        lines = [f"{len(numerical)} numerical columns analysed."]
        for pair in correlations[:5]:
            lines.append(
                f"Strong correlation: {pair.get('column_a')} ↔ {pair.get('column_b')} "
                f"({pair.get('correlation')})"
            )
        return " ".join(lines) if lines else "No EDA results available."

    @staticmethod
    def _viz_text(charts: list[dict[str, Any]]) -> str:
        if not charts:
            return "No visualizations were generated."
        return "; ".join(
            f"{c.get('title')} ({c.get('chart_type')})" for c in charts[:10]
        )

    @staticmethod
    def _insights_text(insights: dict[str, Any]) -> str:
        parts: list[str] = []
        for category, items in insights.items():
            for item in items[:3]:
                parts.append(f"{item.get('title')}: {item.get('description')}")
        return " ".join(parts) if parts else "No insights generated."

    @staticmethod
    def _recommendations_text(recommendations: list[dict[str, Any]]) -> str:
        if not recommendations:
            return "No recommendations available."
        return "; ".join(
            f"{r.get('title')}: {r.get('description')}" for r in recommendations[:5]
        )
