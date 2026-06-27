/**
 * Sidebar navigation with mobile drawer.
 */

import type { LucideIcon } from "lucide-react";
import {
  BarChart3,
  FileText,
  MessageSquare,
  Sparkles,
  Upload,
  X,
} from "lucide-react";
import { NavLink, useParams } from "react-router-dom";

import { cn } from "@/lib/utils";
import { ROUTES } from "@/routes/paths";
import { useAppStore } from "@/store/appStore";

interface NavItem {
  label: string;
  to: string;
  icon: LucideIcon;
  end?: boolean;
}

function buildNavItems(datasetId: string | undefined): NavItem[] {
  return [
    { label: "Upload", to: ROUTES.upload, icon: Upload, end: true },
    {
      label: "Analysis",
      to: datasetId ? ROUTES.analysis(datasetId) : ROUTES.upload,
      icon: BarChart3,
    },
    {
      label: "Chat",
      to: datasetId ? ROUTES.chat(datasetId) : ROUTES.upload,
      icon: MessageSquare,
    },
    {
      label: "Reports",
      to: datasetId ? ROUTES.reports(datasetId) : ROUTES.upload,
      icon: FileText,
    },
  ];
}

export function Sidebar() {
  const { datasetId: routeDatasetId } = useParams<{ datasetId: string }>();
  const activeDataset = useAppStore((s) => s.activeDataset);
  const sidebarOpen = useAppStore((s) => s.sidebarOpen);
  const setSidebarOpen = useAppStore((s) => s.setSidebarOpen);

  const datasetId = routeDatasetId ?? activeDataset?.fileId;
  const navItems = buildNavItems(datasetId);

  const navContent = (
    <>
      <div className="flex items-center justify-between border-b border-white/[0.06] px-5 py-5">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-violet-500 to-indigo-600 shadow-glow-sm">
            <Sparkles className="h-5 w-5 text-white" />
          </div>
          <div>
            <p className="text-sm font-semibold leading-tight text-foreground">Data Analyst</p>
            <p className="text-[11px] text-muted-foreground">Agentic AI Platform</p>
          </div>
        </div>
        <button
          type="button"
          className="rounded-lg p-1.5 text-muted-foreground transition-colors hover:bg-accent hover:text-foreground lg:hidden"
          onClick={() => setSidebarOpen(false)}
          aria-label="Close sidebar"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <nav className="flex-1 space-y-1.5 p-4">
        <p className="mb-2 px-3 text-[10px] font-semibold uppercase tracking-widest text-muted-foreground/70">
          Workspace
        </p>
        {navItems.map(({ to, label, icon: Icon, end }) => (
          <NavLink
            key={label}
            to={to}
            {...(end ? { end: true } : {})}
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) =>
              cn(
                "group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all duration-200",
                isActive
                  ? "nav-item-active"
                  : "text-muted-foreground hover:bg-white/[0.04] hover:text-foreground",
              )
            }
          >
            {({ isActive }) => (
              <>
                <span
                  className={cn(
                    "flex h-8 w-8 items-center justify-center rounded-lg transition-colors",
                    isActive ? "bg-white/20" : "bg-muted/50 group-hover:bg-muted",
                  )}
                >
                  <Icon className="h-4 w-4" />
                </span>
                {label}
              </>
            )}
          </NavLink>
        ))}
      </nav>

      {activeDataset && (
        <div className="border-t border-white/[0.06] p-4">
          <div className="rounded-xl border border-primary/20 bg-primary/5 p-3">
            <p className="text-[10px] font-semibold uppercase tracking-widest text-primary/80">
              Active Dataset
            </p>
            <p
              className="mt-1 truncate text-sm font-medium text-foreground"
              title={activeDataset.filename}
            >
              {activeDataset.filename}
            </p>
            <p className="mt-0.5 truncate font-mono text-[10px] text-muted-foreground">
              {activeDataset.fileId}
            </p>
          </div>
        </div>
      )}
    </>
  );

  return (
    <>
      {sidebarOpen && (
        <button
          type="button"
          className="fixed inset-0 z-40 bg-black/60 backdrop-blur-sm lg:hidden"
          onClick={() => setSidebarOpen(false)}
          aria-label="Close sidebar overlay"
        />
      )}

      <aside
        className={cn(
          "glass-panel-strong fixed inset-y-0 left-0 z-50 flex w-64 flex-col transition-transform duration-300 ease-out lg:translate-x-0",
          sidebarOpen ? "translate-x-0" : "-translate-x-full",
        )}
      >
        {navContent}
      </aside>
    </>
  );
}
