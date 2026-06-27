/**
 * Axios API client — single instance for all backend calls.
 *
 * Base URL comes from `src/config/env.ts` (VITE_API_URL or `/api` proxy in dev).
 */

import axios, { type AxiosError, type AxiosInstance } from "axios";

import { env } from "@/config/env";
import type { ApiError } from "@/types/api";

const apiClient: AxiosInstance = axios.create({
  baseURL: env.apiBaseUrl,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: env.apiTimeoutMs,
});

apiClient.interceptors.request.use((config) => {
  if (env.environment === "development") {
    console.debug(`[api] ${config.method?.toUpperCase() ?? "GET"} ${config.url ?? ""}`);
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError<ApiError>) => {
    const message =
      error.response?.data?.error ??
      error.response?.data?.detail ??
      error.message ??
      "An unexpected error occurred";

    return Promise.reject(new Error(message));
  },
);

export default apiClient;
