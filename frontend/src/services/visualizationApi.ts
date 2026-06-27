/**
 * Visualization API service.
 */

import apiClient from "@/services/api";
import type { VisualizationResponse } from "@/types/chart";
import { env } from "@/config/env";

export async function generateVisualizations(
  datasetId: string,
): Promise<VisualizationResponse> {
  const { data } = await apiClient.post<VisualizationResponse>(
    `/datasets/${datasetId}/visualizations`,
  );
  return data;
}

export function getChartHtmlUrl(datasetId: string, chartId: string): string {
  return `${env.apiBaseUrl}/datasets/${datasetId}/charts/${chartId}`;
}
