/**
 * Embeds a server-generated Plotly HTML chart via iframe.
 */

import { useState } from "react";

import { LoadingSpinner } from "@/components/common/LoadingSpinner";
import { cn } from "@/lib/utils";

interface ChartIframeProps {
  src: string;
  title: string;
  className?: string;
}

export function ChartIframe({ src, title, className }: ChartIframeProps) {
  const [isLoading, setIsLoading] = useState(true);
  const [hasError, setHasError] = useState(false);

  return (
    <div className={cn("relative min-h-[320px] w-full overflow-hidden rounded-lg border border-border bg-background", className)}>
      {isLoading && !hasError && (
        <div className="absolute inset-0 z-10 flex items-center justify-center bg-background/80">
          <LoadingSpinner label="Loading chart…" size="sm" className="py-6" />
        </div>
      )}
      {hasError ? (
        <p className="p-6 text-sm text-destructive" role="alert">
          Failed to load chart: {title}
        </p>
      ) : (
        <iframe
          src={src}
          title={title}
          className="h-[360px] w-full border-0 md:h-[420px]"
          onLoad={() => setIsLoading(false)}
          onError={() => {
            setIsLoading(false);
            setHasError(true);
          }}
          sandbox="allow-scripts allow-same-origin"
        />
      )}
    </div>
  );
}
