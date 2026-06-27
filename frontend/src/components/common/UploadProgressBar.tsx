/**
 * Upload progress indicator.
 */

import { Upload } from "lucide-react";

import { cn } from "@/lib/utils";
import type { UploadProgress } from "@/types/dataset";

interface UploadProgressBarProps {
  progress: UploadProgress;
  filename: string;
  className?: string;
}

export function UploadProgressBar({ progress, filename, className }: UploadProgressBarProps) {
  return (
    <div className={cn("glass-panel animate-in rounded-xl p-5", className)}>
      <div className="mb-3 flex items-center gap-3">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary/15">
          <Upload className="h-4 w-4 animate-pulse text-primary" />
        </div>
        <div className="flex-1">
          <p className="truncate text-sm font-medium text-foreground">{filename}</p>
          <p className="text-xs text-muted-foreground">Uploading…</p>
        </div>
        <span className="text-sm font-semibold tabular-nums text-primary">{progress.percentage}%</span>
      </div>
      <div className="h-2 w-full overflow-hidden rounded-full bg-muted">
        <div
          className="h-full rounded-full bg-gradient-to-r from-violet-600 to-indigo-500 transition-all duration-300 ease-out"
          style={{ width: `${progress.percentage}%` }}
          role="progressbar"
          aria-valuenow={progress.percentage}
          aria-valuemin={0}
          aria-valuemax={100}
        />
      </div>
    </div>
  );
}
