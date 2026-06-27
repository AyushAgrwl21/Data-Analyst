/**
 * Analysis API service.
 */

import apiClient from "@/services/api";
import type { DatasetAnalysisResponse } from "@/types/analysis";
import type { EDAResponse } from "@/types/eda";
import type { InsightResponse } from "@/types/insights";

export async function fetchAnalysis(
  datasetId: string,
): Promise<DatasetAnalysisResponse> {
  const { data } = await apiClient.get<DatasetAnalysisResponse>(
    `/datasets/${datasetId}/analysis`,
  );
  return data;
}

export async function fetchEda(datasetId: string): Promise<EDAResponse> {
  const { data } = await apiClient.get<EDAResponse>(
    `/datasets/${datasetId}/eda`,
  );
  return data;
}

export async function fetchInsights(
  datasetId: string,
  useGemini = false,
): Promise<InsightResponse> {
  const { data } = await apiClient.post<InsightResponse>(
    `/datasets/${datasetId}/insights`,
    null,
    { params: { use_gemini: useGemini } },
  );
  return data;
}

export async function runCleaning(datasetId: string): Promise<unknown> {
  const { data } = await apiClient.post(`/datasets/${datasetId}/clean`);
  return data;
}
