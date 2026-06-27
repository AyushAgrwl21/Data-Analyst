/**
 * Loading spinner with optional label.
 */

import { Loader2 } from "lucide-react";

import { cn } from "@/lib/utils";

interface LoadingSpinnerProps {
  label?: string;
  className?: string;
  size?: "sm" | "md" | "lg";
}

const sizeMap = {
  sm: "h-4 w-4",
  md: "h-8 w-8",
  lg: "h-12 w-12",
};

export function LoadingSpinner({ label = "Loading…", className, size = "md" }: LoadingSpinnerProps) {
  return (
    <div
      className={cn("flex flex-col items-center justify-center gap-3 py-12 text-muted-foreground", className)}
      role="status"
      aria-live="polite"
    >
      <div className="relative">
        <div className="absolute inset-0 animate-ping rounded-full bg-primary/20" />
        <Loader2 className={cn("relative animate-spin text-primary", sizeMap[size])} aria-hidden="true" />
      </div>
      <p className="animate-pulse-soft text-sm">{label}</p>
    </div>
  );
}
