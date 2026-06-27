/**
 * Report generation hooks.
 */

import { useMutation } from "@tanstack/react-query";

import { generateReport } from "@/services/reportApi";

export function useGenerateReport(datasetId: string | undefined) {
  return useMutation({
    mutationFn: () => generateReport(datasetId!, false),
  });
}
