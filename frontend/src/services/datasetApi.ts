/**
 * Dataset upload API service.
 */

import apiClient from "@/services/api";
import type { UploadProgress, UploadResponse } from "@/types/dataset";

const ALLOWED_EXTENSIONS = [".csv", ".xlsx"] as const;

export function isAllowedUploadFile(file: File): boolean {
  const lowerName = file.name.toLowerCase();
  return ALLOWED_EXTENSIONS.some((extension) => lowerName.endsWith(extension));
}

export interface UploadDatasetOptions {
  onProgress?: (progress: UploadProgress) => void;
}

export async function uploadDataset(
  file: File,
  options?: UploadDatasetOptions,
): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append("file", file);

  const { data } = await apiClient.post<UploadResponse>("/upload", formData, {
    headers: {
      "Content-Type": "multipart/form-data",
    },
    onUploadProgress: (event) => {
      if (options?.onProgress === undefined) {
        return;
      }

      const total = event.total ?? file.size;
      const loaded = event.loaded;
      const percentage = total > 0 ? Math.round((loaded / total) * 100) : 0;

      options.onProgress({
        loaded,
        total,
        percentage,
      });
    },
  });

  return data;
}
