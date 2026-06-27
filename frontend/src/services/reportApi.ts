/**
 * Report generation API service.
 */

import apiClient from "@/services/api";
import type { ReportResponse } from "@/types/report";
import { env } from "@/config/env";

export async function generateReport(
  datasetId: string,
  useGemini = false,
): Promise<ReportResponse> {
  const { data } = await apiClient.post<ReportResponse>(
    `/datasets/${datasetId}/reports`,
    null,
    { params: { use_gemini: useGemini }, timeout: 300_000 },
  );
  return data;
}

/** Build a download URL for report files served by the backend. */
export function getReportDownloadUrl(
  datasetId: string,
  format: "html" | "pdf",
): string {
  return `${env.apiBaseUrl}/datasets/${datasetId}/reports/download?format=${format}`;
}
