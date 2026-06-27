/**
 * Application route definitions.
 *
 * Uses nested routes with a shared AppLayout wrapper.
 * Dataset-scoped pages live under /:section/:datasetId.
 */

import { Navigate, Route, Routes } from "react-router-dom";

import { AppLayout } from "@/layouts/AppLayout";
import {
  AnalysisPage,
  ChatPage,
  DashboardPage,
  NotFoundPage,
  ReportsPage,
  UploadPage,
} from "@/pages";
import { ROUTES } from "@/routes/paths";

export function AppRoutes() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route path={ROUTES.home} element={<Navigate to={ROUTES.upload} replace />} />
        <Route path={ROUTES.upload} element={<UploadPage />} />
        <Route path="/dashboard/:datasetId" element={<DashboardPage />} />
        <Route path="/analysis/:datasetId" element={<AnalysisPage />} />
        <Route path="/visualizations/:datasetId" element={<DashboardPage />} />
        <Route path="/chat/:datasetId" element={<ChatPage />} />
        <Route path="/reports/:datasetId" element={<ReportsPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
