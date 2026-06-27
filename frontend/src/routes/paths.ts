/**
 * Centralized route path definitions.
 * Use these constants instead of hard-coded strings across the app.
 */

export const ROUTES = {
  home: "/",
  upload: "/upload",
  dashboard: (datasetId: string) => `/dashboard/${datasetId}`,
  analysis: (datasetId: string) => `/analysis/${datasetId}`,
  visualizations: (datasetId: string) => `/visualizations/${datasetId}`,
  chat: (datasetId: string) => `/chat/${datasetId}`,
  reports: (datasetId: string) => `/reports/${datasetId}`,
} as const;

export interface DatasetRouteParams {
  datasetId: string;
}
