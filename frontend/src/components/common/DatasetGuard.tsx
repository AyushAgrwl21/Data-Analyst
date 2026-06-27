/**
 * Guard for pages that require a dataset ID in the URL.
 */

import { Upload } from "lucide-react";
import { Navigate, useNavigate, useParams } from "react-router-dom";

import { EmptyState } from "@/components/common/EmptyState";
import { ROUTES } from "@/routes/paths";
import { useAppStore } from "@/store/appStore";

interface DatasetGuardProps {
  children: React.ReactNode;
}

export function DatasetGuard({ children }: DatasetGuardProps) {
  const { datasetId } = useParams<{ datasetId: string }>();
  const activeDataset = useAppStore((s) => s.activeDataset);
  const navigate = useNavigate();

  if (!datasetId) {
    if (activeDataset) {
      return <Navigate to={ROUTES.analysis(activeDataset.fileId)} replace />;
    }
    return (
      <EmptyState
        icon={Upload}
        title="No dataset selected"
        description="Upload a CSV or XLSX file to start analysis."
        actionLabel="Go to Upload"
        onAction={() => navigate(ROUTES.upload)}
      />
    );
  }

  return <>{children}</>;
}
