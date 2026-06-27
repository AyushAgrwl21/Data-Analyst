/** Redirect legacy dashboard route to analysis. */

import { Navigate, useParams } from "react-router-dom";

import { ROUTES } from "@/routes/paths";

export function DashboardPage() {
  const { datasetId } = useParams<{ datasetId: string }>();
  if (datasetId) {
    return <Navigate to={ROUTES.analysis(datasetId)} replace />;
  }
  return <Navigate to={ROUTES.upload} replace />;
}
