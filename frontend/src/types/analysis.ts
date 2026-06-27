/** Analysis API types — mirrors backend DatasetAnalysisResponse. */

export type ColumnType = "numerical" | "categorical" | "datetime";

export interface NumericalColumnStats {
  min: number | null;
  max: number | null;
  mean: number | null;
  median: number | null;
  std: number | null;
}

export interface CategoricalValueCount {
  value: string;
  count: number;
}

export interface CategoricalColumnStats {
  top_values: CategoricalValueCount[];
}

export interface DatetimeColumnStats {
  min: string | null;
  max: string | null;
}

export interface ColumnAnalysis {
  name: string;
  dtype: string;
  column_type: ColumnType;
  null_count: number;
  null_percentage: number;
  unique_count: number;
  numerical_stats: NumericalColumnStats | null;
  categorical_stats: CategoricalColumnStats | null;
  datetime_stats: DatetimeColumnStats | null;
}

export interface AnalysisSummary {
  column_names: string[];
  numerical_columns: string[];
  categorical_columns: string[];
  datetime_columns: string[];
  total_missing_values: number;
  columns_with_missing_values: string[];
}

export interface DatasetAnalysisResponse {
  dataset_id: string;
  row_count: number;
  column_count: number;
  duplicate_row_count: number;
  memory_usage_bytes: number;
  summary: AnalysisSummary;
  columns: ColumnAnalysis[];
}
