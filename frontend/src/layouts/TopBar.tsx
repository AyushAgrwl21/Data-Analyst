/**
 * Top bar with menu toggle and connection status.
 */

import { Menu, Wifi, WifiOff } from "lucide-react";
import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";

import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { useAppStore } from "@/store/appStore";

const pageTitles: Record<string, string> = {
  "/upload": "Upload",
};

export function TopBar() {
  const location = useLocation();
  const { setSidebarOpen } = useAppStore();
  const [isOnline, setIsOnline] = useState<boolean | null>(null);

  useEffect(() => {
    fetch("/api/health")
      .then((r) => setIsOnline(r.ok))
      .catch(() => setIsOnline(false));
  }, []);

  const pageTitle =
    pageTitles[location.pathname] ??
    (location.pathname.startsWith("/analysis")
      ? "Analysis"
      : location.pathname.startsWith("/chat")
        ? "Chat"
        : location.pathname.startsWith("/reports")
          ? "Reports"
          : "Dashboard");

  return (
    <header className="glass-panel sticky top-0 z-30 flex h-14 items-center justify-between border-b border-white/[0.06] px-4 sm:px-6 lg:px-8">
      <div className="flex items-center gap-3">
        <Button
          variant="ghost"
          size="icon"
          className="lg:hidden"
          onClick={() => setSidebarOpen(true)}
          aria-label="Open sidebar"
        >
          <Menu className="h-5 w-5" />
        </Button>
        <div>
          <p className="text-[10px] font-medium uppercase tracking-widest text-muted-foreground">
            Workspace
          </p>
          <p className="text-sm font-semibold text-foreground">{pageTitle}</p>
        </div>
      </div>

      <div
        className={cn(
          "flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs font-medium transition-colors",
          isOnline === true && "border-emerald-500/30 bg-emerald-500/10 text-emerald-400",
          isOnline === false && "border-red-500/30 bg-red-500/10 text-red-400",
          isOnline === null && "border-border bg-muted/50 text-muted-foreground",
        )}
      >
        {isOnline === true ? (
          <>
            <span className="relative flex h-2 w-2">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75" />
              <span className="relative inline-flex h-2 w-2 rounded-full bg-emerald-500" />
            </span>
            <Wifi className="h-3.5 w-3.5" />
            API Connected
          </>
        ) : isOnline === false ? (
          <>
            <WifiOff className="h-3.5 w-3.5" />
            API Offline
          </>
        ) : (
          <>
            <span className="h-2 w-2 animate-pulse rounded-full bg-muted-foreground" />
            Checking…
          </>
        )}
      </div>
    </header>
  );
}
