/**
 * Global app state — active dataset context shared across pages.
 */

import { create } from "zustand";
import { persist } from "zustand/middleware";

import type { UploadResponse } from "@/types/dataset";

interface DatasetMeta {
  fileId: string;
  filename: string;
  rowCount: number;
  columnCount: number;
}

interface AppState {
  activeDataset: DatasetMeta | null;
  sidebarOpen: boolean;
  setActiveDataset: (meta: DatasetMeta) => void;
  setFromUpload: (response: UploadResponse) => void;
  clearActiveDataset: () => void;
  setSidebarOpen: (open: boolean) => void;
}

export const useAppStore = create<AppState>()(
  persist(
    (set) => ({
      activeDataset: null,
      sidebarOpen: false,
      setActiveDataset: (meta) => set({ activeDataset: meta }),
      setSidebarOpen: (open) => set({ sidebarOpen: open }),
      setFromUpload: (response) =>
        set({
          activeDataset: {
            fileId: response.file_id,
            filename: response.filename,
            rowCount: response.row_count,
            columnCount: response.column_count,
          },
        }),
      clearActiveDataset: () => set({ activeDataset: null }),
    }),
    { name: "data-analyst-app" },
  ),
);
