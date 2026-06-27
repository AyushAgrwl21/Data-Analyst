/**
 * Column-level analysis table.
 */

import { Badge } from "@/components/analysis/ColumnTypeBadge";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { ColumnAnalysis } from "@/types/analysis";

interface ColumnAnalysisTableProps {
  columns: ColumnAnalysis[];
}

export function ColumnAnalysisTable({ columns }: ColumnAnalysisTableProps) {
  return (
    <div className="rounded-lg border border-border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Column</TableHead>
            <TableHead>Type</TableHead>
            <TableHead>Dtype</TableHead>
            <TableHead className="text-right">Nulls</TableHead>
            <TableHead className="text-right">Unique</TableHead>
            <TableHead className="hidden md:table-cell">Summary</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {columns.map((col) => (
            <TableRow key={col.name}>
              <TableCell className="font-medium">{col.name}</TableCell>
              <TableCell>
                <Badge type={col.column_type} />
              </TableCell>
              <TableCell className="text-muted-foreground">{col.dtype}</TableCell>
              <TableCell className="text-right">
                {col.null_count}
                <span className="ml-1 text-xs text-muted-foreground">({col.null_percentage.toFixed(1)}%)</span>
              </TableCell>
              <TableCell className="text-right">{col.unique_count}</TableCell>
              <TableCell className="hidden max-w-xs truncate text-muted-foreground md:table-cell">
                {col.numerical_stats
                  ? `μ=${col.numerical_stats.mean?.toFixed(2) ?? "—"}, σ=${col.numerical_stats.std?.toFixed(2) ?? "—"}`
                  : col.categorical_stats?.top_values[0]
                    ? `Top: ${col.categorical_stats.top_values[0].value}`
                    : "—"}
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
