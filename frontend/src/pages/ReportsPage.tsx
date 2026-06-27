/**
 * Reports page — generate and download PDF/HTML reports.
 */

import { useParams } from "react-router-dom";
import { toast } from "sonner";
import { CheckCircle2 } from "lucide-react";

import { DatasetGuard } from "@/components/common/DatasetGuard";
import { PageHeader } from "@/components/common/PageHeader";
import { ReportCard } from "@/components/reports/ReportCard";
import { useGenerateReport } from "@/hooks/useReports";
import { useAppStore } from "@/store/appStore";

const reportSections = [
  "Executive Summary",
  "Dataset Overview",
  "Data Quality",
  "EDA Results",
  "Visualizations",
  "Insights & Recommendations",
];

export function ReportsPage() {
  const { datasetId } = useParams<{ datasetId: string }>();
  const activeDataset = useAppStore((s) => s.activeDataset);
  const { mutateAsync, data, isPending, error, reset } = useGenerateReport(datasetId);

  const handleGenerate = async () => {
    reset();
    try {
      await mutateAsync();
      toast.success("Report generated", {
        description: "Your HTML and PDF reports are ready to download.",
      });
    } catch (err) {
      toast.error("Report generation failed", {
        description: err instanceof Error ? err.message : "Unknown error",
      });
    }
  };

  return (
    <DatasetGuard>
      <div className="mx-auto max-w-3xl space-y-8">
        <PageHeader
          badge="Reports"
          title="Export your analysis"
          description={`Generate downloadable reports for ${activeDataset?.filename ?? "your dataset"}.`}
        />

        <ReportCard
          datasetId={datasetId!}
          report={data ?? null}
          isGenerating={isPending}
          onGenerate={() => void handleGenerate()}
          error={error}
        />

        <section className="glass-panel animate-in-delay-2 rounded-xl p-6">
          <p className="text-sm font-semibold text-foreground">Report sections include</p>
          <ul className="mt-4 grid gap-2 sm:grid-cols-2">
            {reportSections.map((section) => (
              <li key={section} className="flex items-center gap-2 text-sm text-muted-foreground">
                <CheckCircle2 className="h-4 w-4 shrink-0 text-primary/70" />
                {section}
              </li>
            ))}
          </ul>
        </section>
      </div>
    </DatasetGuard>
  );
}
