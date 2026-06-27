"""
Visualization agent — auto-generates Plotly charts and saves them as HTML.

Chart types:
- Numerical: histogram, box plot
- Categorical: bar chart
- Datetime: line chart
- Correlation: heatmap
"""

from __future__ import annotations

import logging
import uuid
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pandas.api.types import is_datetime64_any_dtype, is_numeric_dtype

from app.schemas.chart import ChartMetadata, ChartType, VisualizationResponse
from app.schemas.eda import EDAResponse

logger = logging.getLogger(__name__)

_MAX_NUMERICAL_CHARTS = 5
_MAX_CATEGORICAL_CHARTS = 5
_MAX_DATETIME_CHARTS = 3
_TOP_BAR_CATEGORIES = 15


class VisualizationAgent:
    """Generates Plotly visualizations and persists them as standalone HTML files."""

    def generate(
        self,
        dataframe: pd.DataFrame,
        dataset_id: str,
        output_dir: Path,
        eda_result: EDAResponse | None = None,
    ) -> VisualizationResponse:
        """Generate all applicable charts and return metadata."""
        output_dir.mkdir(parents=True, exist_ok=True)
        working = self._prepare_dataframe(dataframe)

        charts: list[ChartMetadata] = []
        numerical_columns = self._numerical_columns(working)
        categorical_columns = self._categorical_columns(working)
        datetime_columns = self._datetime_columns(working)

        for column in numerical_columns[:_MAX_NUMERICAL_CHARTS]:
            charts.append(
                self._save_histogram(working, dataset_id, column, output_dir)
            )
            charts.append(
                self._save_box_plot(working, dataset_id, column, output_dir)
            )

        for column in categorical_columns[:_MAX_CATEGORICAL_CHARTS]:
            charts.append(
                self._save_bar_chart(working, dataset_id, column, output_dir)
            )

        for column in datetime_columns[:_MAX_DATETIME_CHARTS]:
            charts.append(
                self._save_line_chart(working, dataset_id, column, output_dir)
            )

        if len(numerical_columns) >= 2:
            charts.append(
                self._save_correlation_heatmap(
                    working,
                    dataset_id,
                    numerical_columns,
                    output_dir,
                )
            )

        logger.info(
            "Generated %d charts for dataset_id=%s",
            len(charts),
            dataset_id,
        )

        return VisualizationResponse(
            dataset_id=dataset_id,
            chart_count=len(charts),
            charts=charts,
        )

    def _prepare_dataframe(self, dataframe: pd.DataFrame) -> pd.DataFrame:
        prepared = dataframe.copy()
        for column in prepared.columns:
            series = prepared[column]
            if is_numeric_dtype(series.dtype) or is_datetime64_any_dtype(series.dtype):
                continue
            parsed = pd.to_datetime(series, errors="coerce", utc=False)
            as_text = series.dropna().astype(str)
            looks_like_date = (
                not as_text.empty and as_text.str.contains(r"[-/]", regex=True).any()
            )
            if (
                looks_like_date
                and parsed.notna().sum() >= max(1, series.notna().sum() // 2)
            ):
                prepared[column] = parsed
        return prepared

    def _numerical_columns(self, dataframe: pd.DataFrame) -> list[str]:
        return [str(column) for column in dataframe.columns if is_numeric_dtype(dataframe[column].dtype)]

    def _categorical_columns(self, dataframe: pd.DataFrame) -> list[str]:
        return [
            str(column)
            for column in dataframe.columns
            if not is_numeric_dtype(dataframe[column].dtype)
            and not is_datetime64_any_dtype(dataframe[column].dtype)
        ]

    def _datetime_columns(self, dataframe: pd.DataFrame) -> list[str]:
        return [
            str(column)
            for column in dataframe.columns
            if is_datetime64_any_dtype(dataframe[column].dtype)
        ]

    def _save_histogram(
        self,
        dataframe: pd.DataFrame,
        dataset_id: str,
        column: str,
        output_dir: Path,
    ) -> ChartMetadata:
        figure = px.histogram(
            dataframe,
            x=column,
            title=f"Histogram — {column}",
            nbins=30,
        )
        return self._write_chart(
            figure=figure,
            dataset_id=dataset_id,
            title=f"Histogram — {column}",
            chart_type=ChartType.HISTOGRAM,
            columns=[column],
            output_dir=output_dir,
            filename_prefix=f"histogram_{column}",
        )

    def _save_box_plot(
        self,
        dataframe: pd.DataFrame,
        dataset_id: str,
        column: str,
        output_dir: Path,
    ) -> ChartMetadata:
        figure = px.box(
            dataframe,
            y=column,
            title=f"Box Plot — {column}",
        )
        return self._write_chart(
            figure=figure,
            dataset_id=dataset_id,
            title=f"Box Plot — {column}",
            chart_type=ChartType.BOX_PLOT,
            columns=[column],
            output_dir=output_dir,
            filename_prefix=f"box_{column}",
        )

    def _save_bar_chart(
        self,
        dataframe: pd.DataFrame,
        dataset_id: str,
        column: str,
        output_dir: Path,
    ) -> ChartMetadata:
        counts = (
            dataframe[column]
            .astype("string")
            .value_counts(dropna=True)
            .head(_TOP_BAR_CATEGORIES)
            .reset_index()
        )
        counts.columns = [column, "count"]
        figure = px.bar(
            counts,
            x=column,
            y="count",
            title=f"Bar Chart — {column}",
        )
        return self._write_chart(
            figure=figure,
            dataset_id=dataset_id,
            title=f"Bar Chart — {column}",
            chart_type=ChartType.BAR_CHART,
            columns=[column],
            output_dir=output_dir,
            filename_prefix=f"bar_{column}",
        )

    def _save_line_chart(
        self,
        dataframe: pd.DataFrame,
        dataset_id: str,
        column: str,
        output_dir: Path,
    ) -> ChartMetadata:
        trend_frame = pd.DataFrame({column: pd.to_datetime(dataframe[column], errors="coerce")})
        trend_frame = trend_frame.dropna()
        trend_frame["period"] = trend_frame[column].dt.to_period("M").astype(str)
        grouped = trend_frame.groupby("period").size().reset_index(name="count")

        figure = px.line(
            grouped,
            x="period",
            y="count",
            title=f"Line Chart — {column} (monthly frequency)",
            markers=True,
        )
        return self._write_chart(
            figure=figure,
            dataset_id=dataset_id,
            title=f"Line Chart — {column}",
            chart_type=ChartType.LINE_CHART,
            columns=[column],
            output_dir=output_dir,
            filename_prefix=f"line_{column}",
        )

    def _save_correlation_heatmap(
        self,
        dataframe: pd.DataFrame,
        dataset_id: str,
        numerical_columns: list[str],
        output_dir: Path,
    ) -> ChartMetadata:
        correlation = dataframe[numerical_columns].corr(numeric_only=True)
        figure = px.imshow(
            correlation,
            text_auto=".2f",
            title="Correlation Heatmap",
            color_continuous_scale="RdBu_r",
            zmin=-1,
            zmax=1,
        )
        return self._write_chart(
            figure=figure,
            dataset_id=dataset_id,
            title="Correlation Heatmap",
            chart_type=ChartType.HEATMAP,
            columns=numerical_columns,
            output_dir=output_dir,
            filename_prefix="correlation_heatmap",
        )

    def _write_chart(
        self,
        *,
        figure: go.Figure,
        dataset_id: str,
        title: str,
        chart_type: ChartType,
        columns: list[str],
        output_dir: Path,
        filename_prefix: str,
    ) -> ChartMetadata:
        chart_id = str(uuid.uuid4())
        safe_prefix = "".join(char if char.isalnum() or char in {"_", "-"} else "_" for char in filename_prefix)
        html_path = output_dir / f"{safe_prefix}_{chart_id}.html"
        figure.write_html(str(html_path), include_plotlyjs="cdn", full_html=True)

        file_size = html_path.stat().st_size
        return ChartMetadata(
            chart_id=chart_id,
            dataset_id=dataset_id,
            title=title,
            chart_type=chart_type,
            columns=columns,
            html_path=str(html_path),
            file_size_bytes=file_size,
        )
