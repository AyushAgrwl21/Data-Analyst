/**
 * Analysis React Query hooks.
 */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import {
  fetchAnalysis,
  fetchEda,
  fetchInsights,
  runCleaning,
} from "@/services/analysisApi";
import { generateVisualizations } from "@/services/visualizationApi";
import { runPipeline } from "@/services/pipelineApi";

export const analysisKeys = {
  all: ["analysis"] as const,
  detail: (id: string) => [...analysisKeys.all, id] as const,
  eda: (id: string) => [...analysisKeys.all, "eda", id] as const,
  insights: (id: string) => [...analysisKeys.all, "insights", id] as const,
  visualizations: (id: string) => [...analysisKeys.all, "viz", id] as const,
};

export function useAnalysis(datasetId: string | undefined) {
  return useQuery({
    queryKey: analysisKeys.detail(datasetId ?? ""),
    queryFn: () => fetchAnalysis(datasetId!),
    enabled: Boolean(datasetId),
  });
}

export function useEda(datasetId: string | undefined) {
  return useQuery({
    queryKey: analysisKeys.eda(datasetId ?? ""),
    queryFn: () => fetchEda(datasetId!),
    enabled: Boolean(datasetId),
  });
}

export function useInsights(datasetId: string | undefined, enabled = true) {
  return useQuery({
    queryKey: analysisKeys.insights(datasetId ?? ""),
    queryFn: () => fetchInsights(datasetId!, false),
    enabled: Boolean(datasetId) && enabled,
  });
}

export function useVisualizations(datasetId: string | undefined, enabled = true) {
  return useQuery({
    queryKey: analysisKeys.visualizations(datasetId ?? ""),
    queryFn: () => generateVisualizations(datasetId!),
    enabled: Boolean(datasetId) && enabled,
  });
}

export function useRunPipeline(datasetId: string | undefined) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => runPipeline(datasetId!, false),
    onSuccess: () => {
      if (datasetId) {
        void queryClient.invalidateQueries({ queryKey: analysisKeys.detail(datasetId) });
        void queryClient.invalidateQueries({ queryKey: analysisKeys.eda(datasetId) });
        void queryClient.invalidateQueries({ queryKey: analysisKeys.insights(datasetId) });
        void queryClient.invalidateQueries({ queryKey: analysisKeys.visualizations(datasetId) });
      }
    },
  });
}

export function useRunCleaning(datasetId: string | undefined) {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: () => runCleaning(datasetId!),
    onSuccess: () => {
      if (datasetId) {
        void queryClient.invalidateQueries({ queryKey: analysisKeys.detail(datasetId) });
        void queryClient.invalidateQueries({ queryKey: analysisKeys.eda(datasetId) });
      }
    },
  });
}
