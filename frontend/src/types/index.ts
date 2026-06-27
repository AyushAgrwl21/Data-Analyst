export type { UploadProgress, UploadResponse } from "@/types/dataset";
export type { ApiError, ApiResponse, HealthResponse } from "@/types/api";
export type * from "@/types/analysis";
export type * from "@/types/eda";
export type * from "@/types/chart";
export type * from "@/types/chat";
export type * from "@/types/report";
export type * from "@/types/insights";
export type * from "@/types/pipeline";

export type DatasetStatus =
  | "uploaded"
  | "processing"
  | "analysed"
  | "cleaned"
  | "error";

export interface Dataset {
  id: string;
  filename: string;
  original_filename: string;
  file_size: number;
  row_count: number | null;
  column_count: number | null;
  status: DatasetStatus;
  created_at: string;
  updated_at: string;
}
