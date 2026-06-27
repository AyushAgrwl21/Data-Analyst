/**
 * Dataset overview metrics grid.
 */

import { Columns3, Copy, Database, HardDrive } from "lucide-react";

import { StatCard } from "@/components/common/StatCard";
import type { DatasetAnalysisResponse } from "@/types/analysis";

interface AnalysisOverviewProps {
  analysis: DatasetAnalysisResponse;
}

export function AnalysisOverview({ analysis }: AnalysisOverviewProps) {
  const memoryKb = Math.round(analysis.memory_usage_bytes / 1024);

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
      <StatCard label="Rows" value={analysis.row_count.toLocaleString()} icon={Database} accent="violet" />
      <StatCard label="Columns" value={analysis.column_count} icon={Columns3} accent="cyan" />
      <StatCard label="Duplicates" value={analysis.duplicate_row_count} icon={Copy} accent="amber" />
      <StatCard label="Memory" value={`${memoryKb} KB`} icon={HardDrive} hint="In-memory footprint" accent="emerald" />
    </div>
  );
}
