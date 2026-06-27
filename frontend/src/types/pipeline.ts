/** Pipeline API types. */

import type { DatasetAnalysisResponse } from "@/types/analysis";
import type { ChatQueryResponse } from "@/types/chat";
import type { VisualizationResponse } from "@/types/chart";
import type { EDAResponse } from "@/types/eda";
import type { InsightResponse } from "@/types/insights";

export interface ExecutionLogEntry {
  step: string;
  status: string;
  message: string;
  attempt: number;
  duration_ms?: number | null;
  timestamp?: string;
}

export interface PipelineResponse {
  dataset_id: string;
  status: string;
  error: string | null;
  failed_steps: string[];
  execution_log: ExecutionLogEntry[];
  analysis_result: DatasetAnalysisResponse | null;
  cleaning_result: Record<string, unknown> | null;
  eda_result: EDAResponse | null;
  visualization_result: VisualizationResponse | null;
  insight_result: InsightResponse | null;
}
