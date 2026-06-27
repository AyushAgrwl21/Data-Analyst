/**
 * EDA charts built from API data using Plotly.
 */

import { PlotlyChart } from "@/components/common/PlotlyChart";
import type { EDAResponse } from "@/types/eda";
import type { Data, Layout } from "plotly.js";

interface EDAChartsProps {
  eda: EDAResponse;
}

export function EDACharts({ eda }: EDAChartsProps) {
  const numerical = eda.descriptive_statistics.numerical;
  const correlations = eda.correlation_analysis.strong_correlations;

  const nullChartData: Data[] = [
    {
      type: "bar",
      x: numerical.map((c) => c.column),
      y: numerical.map((c) => c.count),
      marker: { color: "#2563eb" },
      name: "Non-null count",
    },
  ];

  const nullLayout: Partial<Layout> = {
    title: { text: "Numerical Column Counts", font: { size: 14 } },
    xaxis: { title: { text: "Column" } },
    yaxis: { title: { text: "Count" } },
  };

  const corrData: Data[] = correlations.length
    ? [
        {
          type: "bar",
          x: correlations.map((p) => `${p.column_a} / ${p.column_b}`),
          y: correlations.map((p) => p.correlation),
          marker: {
            color: correlations.map((p) => (p.correlation >= 0 ? "#16a34a" : "#dc2626")),
          },
        },
      ]
    : [];

  const corrLayout: Partial<Layout> = {
    title: { text: "Strong Correlations", font: { size: 14 } },
    xaxis: { tickangle: -30 },
    yaxis: { title: { text: "Pearson r" }, range: [-1, 1] },
  };

  const meanData: Data[] = [
    {
      type: "bar",
      x: numerical.map((c) => c.column),
      y: numerical.map((c) => c.mean ?? 0),
      marker: { color: "#7c3aed" },
    },
  ];

  const meanLayout: Partial<Layout> = {
    title: { text: "Column Means", font: { size: 14 } },
    xaxis: { title: { text: "Column" } },
    yaxis: { title: { text: "Mean" } },
  };

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
      {numerical.length > 0 && (
        <>
          <div className="rounded-lg border border-border p-4">
            <PlotlyChart data={nullChartData} layout={nullLayout} />
          </div>
          <div className="rounded-lg border border-border p-4">
            <PlotlyChart data={meanData} layout={meanLayout} />
          </div>
        </>
      )}
      {correlations.length > 0 && (
        <div className="rounded-lg border border-border p-4 lg:col-span-2">
          <PlotlyChart data={corrData} layout={corrLayout} />
        </div>
      )}
      {numerical.length === 0 && correlations.length === 0 && (
        <p className="text-sm text-muted-foreground">No numerical EDA data available for charts.</p>
      )}
    </div>
  );
}
