/**
 * Upload API response returned by POST /api/upload.
 */

export interface UploadResponse {
  file_id: string;
  filename: string;
  row_count: number;
  column_count: number;
}

export interface UploadProgress {
  loaded: number;
  total: number;
  percentage: number;
}
