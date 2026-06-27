/** EDA API types — mirrors backend EDAResponse. */

export interface NumericalDescriptiveStats {
  column: string;
  count: number;
  mean: number | null;
  std: number | null;
  min: number | null;
  q1: number | null;
  median: number | null;
  q3: number | null;
  max: number | null;
}

export interface CategoricalDescriptiveStats {
  column: string;
  count: number;
  unique: number;
  top_value: string | null;
  top_frequency: number | null;
  null_count: number;
}

export interface CorrelationPair {
  column_a: string;
  column_b: string;
  correlation: number;
}

export interface CorrelationAnalysis {
  method: string;
  pairs: CorrelationPair[];
  strong_correlations: CorrelationPair[];
}

export interface DistributionSummary {
  column: string;
  skewness: number | null;
  kurtosis: number | null;
  distribution_hint: string;
}

export interface EDAResponse {
  dataset_id: string;
  row_count: number;
  column_count: number;
  descriptive_statistics: {
    numerical: NumericalDescriptiveStats[];
    categorical: CategoricalDescriptiveStats[];
    datetime: unknown[];
  };
  correlation_analysis: CorrelationAnalysis;
  distribution_analysis: {
    columns: DistributionSummary[];
  };
  category_summaries: { columns: unknown[] };
  trend_summaries: { columns: unknown[] };
}
