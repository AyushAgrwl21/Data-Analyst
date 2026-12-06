/**
 * Report generation card with download links.
 */

import { Download, FileText, Loader2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { getReportDownloadUrl } from "@/services/reportApi";
import type { ReportResponse } from "@/types/report";

interface ReportCardProps {
  datasetId: string;
  report: ReportResponse | null;
  isGenerating: boolean;
  onGenerate: () => void;
  error: unknown;
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  return `${(bytes / 1024).toFixed(1)} KB`;
}

export function ReportCard({ datasetId, report, isGenerating, onGenerate, error }: ReportCardProps) {
  return (
    <Card className="relative animate-in-delay-1 overflow-hidden">
      <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-primary/50 to-transparent" />
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary/15">
            <FileText className="h-5 w-5 text-primary" />
          </div>
          Analysis Report
        </CardTitle>
        <CardDescription>
          Generate a PDF and HTML report with executive summary, EDA results, visualizations, and
          recommendations.
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-4">
        <Button onClick={onGenerate} disabled={isGenerating} className="w-full sm:w-auto">
          {isGenerating ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Generating report…
            </>
          ) : (
            "Generate Report"
          )}
        </Button>

        {error instanceof Error && (
          <p className="text-sm text-destructive" role="alert">
            {error.message}
          </p>
        )}

        {report && (
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
            {(["html", "pdf"] as const).map((format) => (
              <a
                key={format}
                href={getReportDownloadUrl(datasetId, format)}
                target="_blank"
                rel="noopener noreferrer"
                className="group flex items-center justify-between rounded-xl border border-white/10 bg-muted/30 p-4 transition-all duration-200 hover:border-primary/40 hover:bg-primary/5 hover:shadow-glow-sm"
              >
                <div>
                  <p className="font-medium text-foreground">{format.toUpperCase()} Report</p>
                  <p className="text-xs text-muted-foreground">
                    {formatBytes(
                      format === "html" ? report.file_size_bytes_html : report.file_size_bytes_pdf,
                    )}
                  </p>
                </div>
                <Download className="h-4 w-4 text-muted-foreground transition-transform group-hover:scale-110 group-hover:text-primary" />
              </a>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
