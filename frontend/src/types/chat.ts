/** Chat With Data API types. */

export type ChatIntent =
  | "aggregation"
  | "time_series"
  | "anomaly"
  | "filter"
  | "summary"
  | "ranking"
  | "unknown";

export type AllowedOperation =
  | "groupby_max"
  | "groupby_min"
  | "groupby_sum"
  | "groupby_mean"
  | "groupby_count"
  | "time_series_sum"
  | "time_series_mean"
  | "time_series_count"
  | "anomaly_iqr"
  | "anomaly_zscore"
  | "filter_equals"
  | "sort_desc"
  | "describe"
  | "value_counts"
  | "head";

export interface QueryPlan {
  intent: ChatIntent;
  operation: AllowedOperation;
  group_column: string | null;
  value_column: string | null;
  date_column: string | null;
  filter_value: string | null;
  frequency: string;
  limit: number;
  explanation: string;
}

export interface ChatQueryRequest {
  question: string;
}

export interface ChatQueryResponse {
  dataset_id: string;
  question: string;
  intent: ChatIntent;
  operation: AllowedOperation;
  answer: string;
  plan: QueryPlan;
  columns_used: string[];
  row_count: number;
  data: Record<string, unknown>[];
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  response?: ChatQueryResponse;
  createdAt: string;
}
