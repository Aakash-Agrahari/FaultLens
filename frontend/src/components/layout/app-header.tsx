import { Bell, ChevronRight, Command, Search } from "lucide-react";
import { useLocation } from "react-router-dom";
import type { User } from "@/types/api";

const pageNames: Record<string, string> = {
  "/": "Overview",
  "/incidents": "Incidents",
  "/logs": "Log Explorer",
  "/investigations": "Investigations",
  "/approvals": "Approvals",
  "/workflows": "Workflows",
  "/settings": "Settings",
};

interface AppHeaderProps {
  user: User | null;
}

export default function AppHeader({ user }: AppHeaderProps) {
  const location = useLocation();
  const currentPage = pageNames[location.pathname] ?? "Workspace";
  const userInitial = user?.email?.trim().charAt(0).toUpperCase() || "?";

  return (
    <header className="flex h-[68px] shrink-0 items-center justify-between border-b border-white/[0.07] bg-[#111217]/90 px-5 backdrop-blur-xl md:px-8">
      <div className="flex items-center gap-2 text-sm">
        <span className="hidden text-zinc-500 sm:inline">Workspace</span>
        <ChevronRight size={14} className="hidden text-zinc-700 sm:block" />
        <span className="font-medium text-zinc-100">{currentPage}</span>
      </div>

      <div className="flex items-center gap-2 sm:gap-3">
        <button
          type="button"
          disabled
          title="Global search is not available yet"
          className="hidden h-9 w-56 cursor-not-allowed items-center gap-2 rounded-lg border border-white/[0.08] bg-white/[0.025] px-3 text-left text-xs text-zinc-500 opacity-70 md:flex"
        >
          <Search size={14} />
          <span className="flex-1">Search anything...</span>
          <span className="flex items-center gap-1 rounded border border-white/10 px-1.5 py-0.5 text-[10px]">
            <Command size={10} /> K
          </span>
        </button>

        <button
          type="button"
          disabled
          title="Notifications are not available yet"
          className="flex h-9 w-9 cursor-not-allowed items-center justify-center rounded-lg text-zinc-500 opacity-70"
          aria-label="Notifications"
        >
          <Bell size={17} />
        </button>

        <div className="h-5 w-px bg-white/10" />

        <div
          title={user?.email ?? "Loading account..."}
          className="flex h-9 w-9 items-center justify-center rounded-full border border-white/10 bg-gradient-to-br from-blue-500 to-violet-600 text-xs font-semibold text-white"
        >
          {userInitial}
        </div>
      </div>
    </header>
  );
}