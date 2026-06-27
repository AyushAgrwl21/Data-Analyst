/**
 * Upload page — drag-and-drop CSV/XLSX upload with progress feedback.
 */

import { Database, FileSpreadsheet, Sparkles, Zap } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";

import { ErrorAlert } from "@/components/common/ErrorAlert";
import { FileDropzone } from "@/components/common/FileDropzone";
import { PageHeader } from "@/components/common/PageHeader";
import { UploadProgressBar } from "@/components/common/UploadProgressBar";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useUpload } from "@/hooks/useUpload";
import { ROUTES } from "@/routes/paths";
import { useAppStore } from "@/store/appStore";

const features = [
  {
    icon: Sparkles,
    title: "AI-Powered EDA",
    description: "Automated profiling, cleaning, and statistical analysis.",
  },
  {
    icon: Zap,
    title: "Instant Insights",
    description: "Natural-language chat and actionable recommendations.",
  },
  {
    icon: Database,
    title: "Smart Reports",
    description: "Export polished PDF and HTML reports in one click.",
  },
];

export function UploadPage() {
  const navigate = useNavigate();
  const setFromUpload = useAppStore((s) => s.setFromUpload);
  const { upload, isUploading, progress, error } = useUpload();
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const handleFileSelected = async (file: File) => {
    setSelectedFile(file);

    try {
      const result = await upload(file);
      setFromUpload(result);
      toast.success("Upload complete", {
        description: `${result.filename} — ${result.row_count} rows, ${result.column_count} columns`,
      });
      navigate(ROUTES.analysis(result.file_id));
    } catch (uploadError) {
      const message =
        uploadError instanceof Error
          ? uploadError.message
          : "Could not upload the selected file.";
      toast.error("Upload failed", { description: message });
    }
  };

  return (
    <div className="mx-auto max-w-3xl space-y-8">
      <PageHeader
        badge="Get Started"
        title={
          <>
            Upload your <span className="gradient-text">dataset</span>
          </>
        }
        description="Drop a CSV or XLSX file to kick off automated analysis, cleaning, visualizations, and AI-powered insights."
      />

      <div className="grid gap-4 sm:grid-cols-3 animate-in-delay-1">
        {features.map(({ icon: Icon, title, description }) => (
          <div
            key={title}
            className="glass-panel interactive-card rounded-xl p-4"
          >
            <div className="mb-3 flex h-9 w-9 items-center justify-center rounded-lg bg-primary/15">
              <Icon className="h-4 w-4 text-primary" />
            </div>
            <p className="text-sm font-semibold text-foreground">{title}</p>
            <p className="mt-1 text-xs leading-relaxed text-muted-foreground">{description}</p>
          </div>
        ))}
      </div>

      <Card className="animate-in-delay-2 overflow-hidden">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <FileSpreadsheet className="h-5 w-5 text-primary" />
            Select a file
          </CardTitle>
          <CardDescription>Maximum 50 MB · CSV or XLSX only</CardDescription>
        </CardHeader>
        <CardContent>
          <FileDropzone onFileSelected={handleFileSelected} disabled={isUploading} />
        </CardContent>
      </Card>

      {isUploading && progress !== null && selectedFile !== null && (
        <UploadProgressBar progress={progress} filename={selectedFile.name} />
      )}

      {error !== null && !isUploading && (
        <ErrorAlert title="Upload failed" message={error.message} />
      )}
    </div>
  );
}
