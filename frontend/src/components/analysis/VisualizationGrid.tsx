/**
 * Server-generated Plotly chart grid.
 */

import { ChartIframe } from "@/components/common/ChartIframe";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { getChartHtmlUrl } from "@/services/visualizationApi";
import type { ChartMetadata } from "@/types/chart";

interface VisualizationGridProps {
  datasetId: string;
  charts: ChartMetadata[];
}

export function VisualizationGrid({ datasetId, charts }: VisualizationGridProps) {
  if (charts.length === 0) {
    return (
      <p className="text-sm text-muted-foreground">No charts generated yet. Run analysis to create visualizations.</p>
    );
  }

  return (
    <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
      {charts.map((chart) => (
        <Card key={chart.chart_id}>
          <CardHeader className="pb-2">
            <CardTitle className="text-base">{chart.title}</CardTitle>
            <p className="text-xs text-muted-foreground">
              {chart.chart_type.replace("_", " ")} · {chart.columns.join(", ")}
            </p>
          </CardHeader>
          <CardContent>
            <ChartIframe
              src={getChartHtmlUrl(datasetId, chart.chart_id)}
              title={chart.title}
            />
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
