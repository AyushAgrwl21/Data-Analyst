/**
 * Shared API request/response types.
 */

export interface ApiError {
  error: string;
  detail: string;
  request_id?: string | null;
}

export interface ApiResponse<T> {
  data: T;
  message?: string;
}

export interface HealthResponse {
  status: string;
  version: string;
  environment: string;
}
