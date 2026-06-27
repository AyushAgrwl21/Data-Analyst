/** Visualization API types. */

export type ChartType =
  | "histogram"
  | "box_plot"
  | "bar_chart"
  | "line_chart"
  | "heatmap";

export interface ChartMetadata {
  chart_id: string;
  dataset_id: string;
  title: string;
  chart_type: ChartType;
  columns: string[];
  html_path: string;
  file_size_bytes: number;
}

export interface VisualizationResponse {
  dataset_id: string;
  chart_count: number;
  charts: ChartMetadata[];
}
