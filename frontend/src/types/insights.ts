/** Insight API types. */

export interface InsightItem {
  title: string;
  description: string;
  severity: string | null;
}

export interface InsightResponse {
  dataset_id: string;
  key_insights: InsightItem[];
  trends: InsightItem[];
  anomalies: InsightItem[];
  recommendations: InsightItem[];
}
