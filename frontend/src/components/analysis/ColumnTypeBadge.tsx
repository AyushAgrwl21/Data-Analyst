/**
 * Column type badge.
 */

import { cn } from "@/lib/utils";
import type { ColumnType } from "@/types/analysis";

const styles: Record<ColumnType, string> = {
  numerical: "bg-blue-100 text-blue-800 dark:bg-blue-950 dark:text-blue-200",
  categorical: "bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-200",
  datetime: "bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-200",
};

export function Badge({ type }: { type: ColumnType }) {
  return (
    <span className={cn("inline-flex rounded-full px-2 py-0.5 text-xs font-medium capitalize", styles[type])}>
      {type}
    </span>
  );
}
