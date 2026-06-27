/**
 * Insights and recommendations panel.
 */

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { InsightItem, InsightResponse } from "@/types/insights";

interface InsightSectionProps {
  title: string;
  items: InsightItem[];
}

function InsightSection({ title, items }: InsightSectionProps) {
  if (items.length === 0) return null;

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">{title}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        {items.map((item, index) => (
          <div key={`${item.title}-${index}`} className="rounded-md border border-border p-3">
            <p className="font-medium text-foreground">{item.title}</p>
            <p className="mt-1 text-sm text-muted-foreground">{item.description}</p>
            {item.severity && (
              <span className="mt-2 inline-block rounded-full bg-muted px-2 py-0.5 text-xs capitalize text-muted-foreground">
                {item.severity}
              </span>
            )}
          </div>
        ))}
      </CardContent>
    </Card>
  );
}

interface InsightsPanelProps {
  insights: InsightResponse;
}

export function InsightsPanel({ insights }: InsightsPanelProps) {
  return (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <InsightSection title="Key Insights" items={insights.key_insights} />
      <InsightSection title="Trends" items={insights.trends} />
      <InsightSection title="Anomalies" items={insights.anomalies} />
      <InsightSection title="Recommendations" items={insights.recommendations} />
    </div>
  );
}
