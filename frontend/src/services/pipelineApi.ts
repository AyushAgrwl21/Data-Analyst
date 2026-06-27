/**
 * Pipeline API service.
 */

import apiClient from "@/services/api";
import type { PipelineResponse } from "@/types/pipeline";

export async function runPipeline(
  datasetId: string,
  useGemini = false,
  maxRetries = 2,
): Promise<PipelineResponse> {
  const { data } = await apiClient.post<PipelineResponse>(
    `/datasets/${datasetId}/pipeline`,
    null,
    {
      params: { use_gemini: useGemini, max_retries: maxRetries },
      timeout: 180_000,
    },
  );
  return data;
}
