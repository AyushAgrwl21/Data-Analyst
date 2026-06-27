/**
 * Dataset upload hook with progress tracking.
 */

import { useMutation } from "@tanstack/react-query";
import { useState } from "react";

import { uploadDataset } from "@/services/datasetApi";
import type { UploadProgress, UploadResponse } from "@/types/dataset";

export function useUpload() {
  const [progress, setProgress] = useState<UploadProgress | null>(null);

  const mutation = useMutation({
    mutationFn: (file: File) =>
      uploadDataset(file, {
        onProgress: (value) => setProgress(value),
      }),
    onMutate: () => {
      setProgress({ loaded: 0, total: 0, percentage: 0 });
    },
    onSettled: () => {
      setProgress(null);
    },
  });

  return {
    upload: mutation.mutateAsync,
    isUploading: mutation.isPending,
    progress,
    error: mutation.error,
    data: mutation.data as UploadResponse | undefined,
  };
}
