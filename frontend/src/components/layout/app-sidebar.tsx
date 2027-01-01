import {
  Activity,
  AlertCircle,
  AudioLines,
  BrainCircuit,
  ChevronLeft,
  ChevronRight,
  CircleHelp,
  LayoutDashboard,
  Settings2,
  ShieldCheck,
  Workflow,
} from "lucide-react";
import { NavLink } from "react-router-dom";
import { useCallback, useEffect, useState } from "react";
import { incidentsService } from "@/services/incidents.service";
import type { User } from "@/types/api";

const navigation = [
  {
    label: "WORKSPACE",
    items: [
      { title: "Overview", path: "/", icon: LayoutDashboard },
      { title: "Incidents", path: "/incidents", icon: AlertCircle },
      { title: "Log Explorer", path: "/logs", icon: AudioLines },
    ],
  },
  {
    label: "INTELLIGENCE",
    items: [
      { title: "Investigations", path: "/investigations", icon: BrainCircuit },
      { title: "Approvals", path: "/approvals", icon: ShieldCheck },
      { title: "Workflows", path: "/workflows", icon: Workflow },
    ],
  },
];

interface AppSidebarProps {
  user: User | null;
  onNavigate?: () => void;
}

export default function AppSidebar({
  user,
  onNavigate,
}: AppSidebarProps) {
  const [collapsed, setCollapsed] = useState(false);
  const [incidentCount, setIncidentCount] = useState(0);

  const loadIncidentCount = useCallback(async () => {
    try {
      const incidents = await incidentsService.getAll();
      setIncidentCount(incidents.length);
    } catch {
      setIncidentCount(0);
    }
  }, []);

  useEffect(() => {
    void loadIncidentCount();

    window.addEventListener(
      "faultlens:incidents-updated",
      loadIncidentCount,
    );

    return () => {
      window.removeEventListener(
        "faultlens:incidents-updated",
        loadIncidentCount,
      );
    };
  }, [loadIncidentCount]);

  const userInitial = user?.email?.trim().charAt(0).toUpperCase() || "?";

  return (
    <aside
      className={`relative flex h-screen shrink-0 flex-col border-r border-white/[0.07] bg-[#101116] transition-all duration-300 ${
        collapsed ? "w-[76px]" : "w-[248px]"
      }`}
    >
      <div className="flex h-[68px] items-center gap-3 border-b border-white/[0.07] px-5">
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-blue-500 text-white shadow-lg shadow-blue-500/20">
          <Activity size={20} strokeWidth={2.4} />
        </div>

        {!collapsed && (
          <div className="min-w-0">
            <h1 className="text-[15px] font-semibold tracking-tight text-white">
              FaultLens
            </h1>
            <p className="text-[10px] font-medium tracking-[0.16em] text-zinc-500">
              INCIDENT INTELLIGENCE
            </p>
          </div>
        )}
      </div>

      <div className="flex-1 overflow-y-auto px-3 py-6">
        {!collapsed && (
          <p className="mb-3 px-3 text-[10px] font-semibold tracking-[0.15em] text-zinc-600">
            NAVIGATION
          </p>
        )}

        {navigation.map((group) => (
          <div key={group.label} className="mb-7">
            {!collapsed && (
              <p className="mb-2 px-3 text-[10px] font-semibold tracking-[0.15em] text-zinc-600">
                {group.label}
              </p>
            )}

            <div className="space-y-1">
              {group.items.map((item) => {
                const Icon = item.icon;

                return (
                  <NavLink
                    key={item.path}
                    to={item.path}
                    end={item.path === "/"}
                    onClick={onNavigate}
                    title={collapsed ? item.title : undefined}
                    className={({ isActive }) =>
                      `group flex items-center gap-3 rounded-lg px-3 py-2.5 text-[13px] transition-all ${
                        isActive
                          ? "bg-blue-500/10 font-medium text-blue-300"
                          : "text-zinc-400 hover:bg-white/[0.045] hover:text-zinc-100"
                      }`
                    }
                  >
                    <Icon
                      size={17}
                      strokeWidth={1.8}
                      className="shrink-0"
                    />

                    {!collapsed && <span>{item.title}</span>}

                    {!collapsed &&
                      item.title === "Incidents" &&
                      incidentCount > 0 && (
                        <span className="ml-auto rounded-md bg-red-500/10 px-1.5 py-0.5 text-[10px] font-medium text-red-400">
                          {incidentCount > 99 ? "99+" : incidentCount}
                        </span>
                      )}
                  </NavLink>
                );
              })}
            </div>
          </div>
        ))}
      </div>

      <div className="space-y-1 border-t border-white/[0.07] p-3">
        <NavLink
          to="/settings"
          onClick={onNavigate}
          title={collapsed ? "Settings" : undefined}
          className={({ isActive }) =>
            `flex items-center gap-3 rounded-lg px-3 py-2.5 text-[13px] transition ${
              isActive
                ? "bg-blue-500/10 text-blue-300"
                : "text-zinc-400 hover:bg-white/[0.045] hover:text-white"
            }`
          }
        >
          <Settings2 size={17} />
          {!collapsed && "Settings"}
        </NavLink>

        <div
          className="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-[13px] text-zinc-500"
          title="Help and support is not available yet"
        >
          <CircleHelp size={17} />
          {!collapsed && "Help & support"}
        </div>

        <div className="mt-3 flex items-center gap-3 border-t border-white/[0.07] pt-4">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-blue-400 to-violet-500 text-[11px] font-semibold text-white">
            {userInitial}
          </div>

          {!collapsed && (
            <div className="min-w-0 flex-1">
              <p className="truncate text-xs font-medium text-zinc-200">
                {user?.email ?? "Loading account..."}
              </p>
              <p className="truncate text-[10px] text-zinc-500">
                Authenticated account
              </p>
            </div>
          )}
        </div>
      </div>

      <button
        onClick={() => setCollapsed(!collapsed)}
        className="absolute -right-3 top-[76px] z-20 flex h-6 w-6 items-center justify-center rounded-full border border-white/10 bg-[#1b1c24] text-zinc-400 shadow-lg transition hover:text-white"
        aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
      >
        {collapsed ? <ChevronRight size={13} /> : <ChevronLeft size={13} />}
      </button>
    </aside>
  );
}