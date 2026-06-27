/**
 * Metric stat card for dashboard grids.
 */

import type { LucideIcon } from "lucide-react";

import { Card, CardContent } from "@/components/ui/card";
import { cn } from "@/lib/utils";

interface StatCardProps {
  label: string;
  value: string | number;
  icon?: LucideIcon;
  hint?: string;
  className?: string;
  accent?: "violet" | "cyan" | "amber" | "emerald";
}

const accentStyles = {
  violet: "from-violet-500/20 to-indigo-500/10 text-violet-400",
  cyan: "from-cyan-500/20 to-blue-500/10 text-cyan-400",
  amber: "from-amber-500/20 to-orange-500/10 text-amber-400",
  emerald: "from-emerald-500/20 to-teal-500/10 text-emerald-400",
};

export function StatCard({
  label,
  value,
  icon: Icon,
  hint,
  className,
  accent = "violet",
}: StatCardProps) {
  return (
    <Card className={cn("group overflow-hidden", className)}>
      <CardContent className="relative p-5 sm:p-6">
        <div className="absolute inset-0 bg-gradient-to-br from-primary/5 to-transparent opacity-0 transition-opacity duration-300 group-hover:opacity-100" />
        <div className="relative flex items-start justify-between gap-2">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-widest text-muted-foreground">
              {label}
            </p>
            <p className="mt-2 text-3xl font-bold tracking-tight text-foreground">{value}</p>
            {hint && <p className="mt-1.5 text-xs text-muted-foreground">{hint}</p>}
          </div>
          {Icon && (
            <div
              className={cn(
                "rounded-xl bg-gradient-to-br p-2.5 transition-transform duration-300 group-hover:scale-110",
                accentStyles[accent],
              )}
            >
              <Icon className="h-5 w-5" aria-hidden="true" />
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  );
}
