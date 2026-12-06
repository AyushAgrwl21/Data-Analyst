/**
 * Plotly chart wrapper — responsive client-side rendering.
 */

import type { Config, Data, Layout } from "plotly.js";
import Plot from "react-plotly.js";

import { cn } from "@/lib/utils";

interface PlotlyChartProps {
  data: Data[];
  layout?: Partial<Layout>;
  config?: Partial<Config>;
  className?: string;
  title?: string;
}

const defaultLayout: Partial<Layout> = {
  autosize: true,
  margin: { l: 48, r: 24, t: 48, b: 48 },
  paper_bgcolor: "transparent",
  plot_bgcolor: "transparent",
  font: { family: "Segoe UI, system-ui, sans-serif", color: "#64748b" },
};

const defaultConfig: Partial<Config> = {
  displayModeBar: false,
  responsive: true,
};

export function PlotlyChart({ data, layout, config, className, title }: PlotlyChartProps) {
  const mergedLayout: Partial<Layout> = { ...defaultLayout, ...layout };
  if (title) {
    delete mergedLayout.title;
  }

  return (
    <figure className={cn("w-full", className)}>
      {title && <figcaption className="mb-2 text-sm font-medium text-foreground">{title}</figcaption>}
      <Plot
        data={data}
        layout={mergedLayout}
        config={{ ...defaultConfig, ...config }}
        style={{ width: "100%", height: "100%" }}
        useResizeHandler
        className="min-h-[280px] w-full"
      />
    </figure>
  );
}
