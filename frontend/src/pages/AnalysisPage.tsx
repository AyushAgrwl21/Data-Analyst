/**
 * Analysis page — dataset profile, EDA, charts, and insights.
 */

import { Play, RefreshCw } from "lucide-react";
import { useParams } from "react-router-dom";
import { toast } from "sonner";

import { AnalysisOverview } from "@/components/analysis/AnalysisOverview";
import { ColumnAnalysisTable } from "@/components/analysis/ColumnAnalysisTable";
import { EDACharts } from "@/components/analysis/EDACharts";
import { InsightsPanel } from "@/components/analysis/InsightsPanel";
import { VisualizationGrid } from "@/components/analysis/VisualizationGrid";
import { DatasetGuard } from "@/components/common/DatasetGuard";
import { QueryError } from "@/components/common/ErrorAlert";
import { LoadingSpinner } from "@/components/common/LoadingSpinner";
import { PageHeader } from "@/components/common/PageHeader";
import { Button } from "@/components/ui/button";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  useAnalysis,
  useEda,
  useInsights,
  useRunPipeline,
  useVisualizations,
} from "@/hooks/useAnalysis";
import { useAppStore } from "@/store/appStore";

export function AnalysisPage() {
  const { datasetId } = useParams<{ datasetId: string }>();
  const activeDataset = useAppStore((s) => s.activeDataset);

  const analysisQuery = useAnalysis(datasetId);
  const edaQuery = useEda(datasetId);
  const insightsQuery = useInsights(datasetId);
  const vizQuery = useVisualizations(datasetId);
  const pipelineMutation = useRunPipeline(datasetId);

  const handleRunPipeline = async () => {
    try {
      const result = await pipelineMutation.mutateAsync();
      if (result.status === "completed") {
        toast.success("Analysis complete", {
          description: "All agents finished successfully.",
        });
      } else {
        toast.warning("Analysis finished with issues", {
          description: result.error ?? "Some steps may have failed.",
        });
      }
      void analysisQuery.refetch();
      void edaQuery.refetch();
      void insightsQuery.refetch();
      void vizQuery.refetch();
    } catch (err) {
      toast.error("Pipeline failed", {
        description: err instanceof Error ? err.message : "Unknown error",
      });
    }
  };

  return (
    <DatasetGuard>
      <div className="space-y-8">
        <PageHeader
          badge="Analysis"
          title="Dataset Insights"
          description={`${activeDataset?.filename ?? "Dataset"} · ${datasetId?.slice(0, 8)}…`}
          actions={
            <>
              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  void analysisQuery.refetch();
                  void edaQuery.refetch();
                  void insightsQuery.refetch();
                  void vizQuery.refetch();
                }}
              >
                <RefreshCw className="h-4 w-4" />
                Refresh
              </Button>
              <Button
                size="sm"
                onClick={() => void handleRunPipeline()}
                disabled={pipelineMutation.isPending}
              >
                <Play className="h-4 w-4" />
                {pipelineMutation.isPending ? "Running…" : "Run Full Pipeline"}
              </Button>
            </>
          }
        />

        {analysisQuery.isLoading && <LoadingSpinner label="Loading analysis…" />}

        {analysisQuery.isError && (
          <QueryError error={analysisQuery.error} onRetry={() => void analysisQuery.refetch()} />
        )}

        {analysisQuery.data && (
          <Tabs defaultValue="overview" className="w-full animate-in-delay-1">
            <TabsList>
              <TabsTrigger value="overview">Overview</TabsTrigger>
              <TabsTrigger value="columns">Columns</TabsTrigger>
              <TabsTrigger value="eda">EDA</TabsTrigger>
              <TabsTrigger value="charts">Charts</TabsTrigger>
              <TabsTrigger value="insights">Insights</TabsTrigger>
            </TabsList>

            <TabsContent value="overview">
              <AnalysisOverview analysis={analysisQuery.data} />
            </TabsContent>

            <TabsContent value="columns">
              <ColumnAnalysisTable columns={analysisQuery.data.columns} />
            </TabsContent>

            <TabsContent value="eda">
              {edaQuery.isLoading && <LoadingSpinner label="Running EDA…" size="sm" />}
              {edaQuery.isError && (
                <QueryError error={edaQuery.error} onRetry={() => void edaQuery.refetch()} />
              )}
              {edaQuery.data && <EDACharts eda={edaQuery.data} />}
            </TabsContent>

            <TabsContent value="charts">
              {vizQuery.isLoading && <LoadingSpinner label="Generating charts…" />}
              {vizQuery.isError && (
                <QueryError error={vizQuery.error} onRetry={() => void vizQuery.refetch()} />
              )}
              {vizQuery.data && datasetId && (
                <VisualizationGrid datasetId={datasetId} charts={vizQuery.data.charts} />
              )}
            </TabsContent>

            <TabsContent value="insights">
              {insightsQuery.isLoading && <LoadingSpinner label="Generating insights…" />}
              {insightsQuery.isError && (
                <QueryError error={insightsQuery.error} onRetry={() => void insightsQuery.refetch()} />
              )}
              {insightsQuery.data && <InsightsPanel insights={insightsQuery.data} />}
            </TabsContent>
          </Tabs>
        )}
      </div>
    </DatasetGuard>
  );
}
