/**
 * Drag-and-drop file upload zone for CSV and XLSX files.
 */

import { FileSpreadsheet, UploadCloud } from "lucide-react";
import type { ChangeEvent, DragEvent, KeyboardEvent } from "react";
import { useCallback, useRef, useState } from "react";

import { cn } from "@/lib/utils";
import { isAllowedUploadFile } from "@/services/datasetApi";

interface FileDropzoneProps {
  onFileSelected: (file: File) => void;
  disabled?: boolean;
  className?: string;
}

export function FileDropzone({ onFileSelected, disabled = false, className }: FileDropzoneProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [validationError, setValidationError] = useState<string | null>(null);

  const validateAndSelect = useCallback(
    (file: File | undefined) => {
      if (file === undefined) {
        return;
      }

      if (!isAllowedUploadFile(file)) {
        setValidationError("Only CSV and XLSX files are supported.");
        return;
      }

      setValidationError(null);
      onFileSelected(file);
    },
    [onFileSelected],
  );

  const handleDragOver = useCallback(
    (event: DragEvent<HTMLDivElement>) => {
      event.preventDefault();
      if (!disabled) {
        setIsDragging(true);
      }
    },
    [disabled],
  );

  const handleDragLeave = useCallback((event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    setIsDragging(false);
  }, []);

  const handleDrop = useCallback(
    (event: DragEvent<HTMLDivElement>) => {
      event.preventDefault();
      setIsDragging(false);
      if (disabled) {
        return;
      }

      const file = event.dataTransfer.files.item(0) ?? undefined;
      validateAndSelect(file);
    },
    [disabled, validateAndSelect],
  );

  const handleInputChange = useCallback(
    (event: ChangeEvent<HTMLInputElement>) => {
      const file = event.target.files?.item(0) ?? undefined;
      validateAndSelect(file);
      event.target.value = "";
    },
    [validateAndSelect],
  );

  return (
    <div className={cn("space-y-3", className)}>
      <div
        role="button"
        tabIndex={disabled ? -1 : 0}
        aria-disabled={disabled}
        onClick={() => {
          if (!disabled) {
            inputRef.current?.click();
          }
        }}
        onKeyDown={(event: KeyboardEvent<HTMLDivElement>) => {
          if ((event.key === "Enter" || event.key === " ") && !disabled) {
            event.preventDefault();
            inputRef.current?.click();
          }
        }}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        className={cn(
          "group relative flex cursor-pointer flex-col items-center justify-center overflow-hidden rounded-xl border-2 border-dashed px-6 py-14 text-center transition-all duration-300",
          isDragging && "scale-[1.02] border-primary bg-primary/10 shadow-glow",
          !isDragging &&
            "border-white/10 hover:border-primary/50 hover:bg-primary/5 hover:shadow-glow-sm",
          disabled && "cursor-not-allowed opacity-60",
        )}
      >
        <div
          className={cn(
            "mb-5 flex h-16 w-16 items-center justify-center rounded-2xl transition-all duration-300",
            isDragging
              ? "scale-110 bg-gradient-to-br from-violet-500 to-indigo-600 shadow-glow"
              : "bg-muted/80 group-hover:bg-primary/20",
          )}
        >
          {isDragging ? (
            <FileSpreadsheet className="h-8 w-8 animate-float text-white" />
          ) : (
            <UploadCloud className="h-8 w-8 text-primary transition-transform group-hover:scale-110" />
          )}
        </div>
        <p className="text-base font-semibold text-foreground">
          {isDragging ? "Drop to upload" : "Drag and drop your dataset here"}
        </p>
        <p className="mt-1.5 text-sm text-muted-foreground">or click to browse files</p>
        <div className="mt-4 flex gap-2">
          {["CSV", "XLSX"].map((fmt) => (
            <span
              key={fmt}
              className="rounded-full border border-white/10 bg-muted/50 px-3 py-0.5 text-xs font-medium text-muted-foreground"
            >
              {fmt}
            </span>
          ))}
        </div>
      </div>

      <input
        ref={inputRef}
        type="file"
        accept=".csv,.xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,text/csv"
        className="hidden"
        disabled={disabled}
        onChange={handleInputChange}
      />

      {validationError !== null && (
        <p className="text-sm text-destructive" role="alert">
          {validationError}
        </p>
      )}
    </div>
  );
}
