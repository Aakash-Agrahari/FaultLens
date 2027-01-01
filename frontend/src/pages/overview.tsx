import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  AlertCircle,
  CheckCircle2,
  Clock3,
  Plus,
  RefreshCw,
  ShieldAlert,
} from "lucide-react";
import { Link } from "react-router-dom";
import StatCard from "../components/dashboard/stat-card";
import IncidentTrend from "../components/dashboard/incident-trend";
import SeverityChart from "../components/dashboard/severity-chart";
import {
  InvestigationActivity,
  RecentIncidents,
} from "../components/dashboard/dashboard-activity";
import { incidentsService } from "@/services/incidents.service";
import type { Incident } from "@/types/api";

export default function Overview() {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);

  const loadIncidents = useCallback(async (initialLoad = false) => {
    if (initialLoad) {
      setLoading(true);
    } else {
      setRefreshing(true);
    }

    setError("");

    try {
      const data = await incidentsService.getAll();

      setIncidents(data);
      setLastUpdated(new Date());
    } catch {
      setError("Unable to refresh dashboard data. Please try again.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    void loadIncidents(true);

    const handleIncidentUpdate = () => {
      void loadIncidents();
    };

    window.addEventListener(
      "faultlens:incidents-updated",
      handleIncidentUpdate,
    );

    return () => {
      window.removeEventListener(
        "faultlens:incidents-updated",
        handleIncidentUpdate,
      );
    };
  }, [loadIncidents]);

  const activeIncidents = incidents.filter(
    (incident) =>
      incident.status !== "resolved" &&
      incident.status !== "closed",
  ).length;

  const criticalIncidents = incidents.filter(
    (incident) => incident.severity === "critical",
  ).length;

  const resolvedIncidents = incidents.filter(
    (incident) =>
      incident.status === "resolved" ||
      incident.status === "closed",
  ).length;

  const now = new Date();

  const greeting =
    now.getHours() < 12
      ? "Good morning"
      : now.getHours() < 17
        ? "Good afternoon"
        : "Good evening";

  const formattedDate = now.toLocaleDateString("en-US", {
    weekday: "long",
    month: "long",
    day: "numeric",
    year: "numeric",
  });

  const formattedUpdate = lastUpdated
    ? lastUpdated.toLocaleTimeString("en-US", {
        hour: "numeric",
        minute: "2-digit",
      })
    : null;

  return (
    <div className="mx-auto w-full max-w-[1600px] space-y-7 p-5 md:p-8">
      <section className="flex flex-col justify-between gap-5 lg:flex-row lg:items-end">
        <div>
          <div className="mb-3 flex flex-wrap items-center gap-2">
            <span className="text-xs font-medium text-zinc-500">
              {formattedDate}
            </span>

            <span className="h-1 w-1 rounded-full bg-zinc-700" />

            <span className="text-[10px] font-semibold tracking-[0.14em] text-blue-400">
              WORKSPACE OVERVIEW
            </span>
          </div>

          <h1 className="text-2xl font-semibold tracking-tight text-white md:text-[30px]">
            {greeting}
          </h1>

          <p className="mt-2 text-sm text-zinc-500">
            Here's what's happening across your incident workspace.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="mr-2 hidden text-right sm:block">
            <p className="text-[10px] text-zinc-600">Dashboard data</p>
            <p className="mt-1 text-[11px] text-zinc-400">
              {formattedUpdate ? `Updated at ${formattedUpdate}` : "Not updated yet"}
            </p>
          </div>

          <button
            type="button"
            onClick={() => void loadIncidents()}
            disabled={loading || refreshing}
            className="inline-flex items-center gap-2 rounded-lg border border-white/[0.09] bg-white/[0.025] px-3.5 py-2.5 text-xs font-medium text-zinc-300 transition hover:border-white/[0.16] hover:bg-white/[0.05] hover:text-white disabled:cursor-not-allowed disabled:opacity-50"
          >
            <RefreshCw
              size={14}
              className={refreshing ? "animate-spin" : ""}
            />
            {refreshing ? "Refreshing" : "Refresh"}
          </button>

          <Link
            to="/incidents"
            className="inline-flex items-center gap-2 rounded-lg bg-blue-500 px-3.5 py-2.5 text-xs font-semibold text-white shadow-lg shadow-blue-500/10 transition hover:bg-blue-400"
          >
            <Plus size={15} />
            New incident
          </Link>
        </div>
      </section>

      {error && (
        <div className="flex flex-col gap-3 rounded-xl border border-red-400/15 bg-red-400/[0.05] p-4 sm:flex-row sm:items-center sm:justify-between">
          <p className="text-xs text-red-300">{error}</p>

          <button
            type="button"
            onClick={() => void loadIncidents()}
            disabled={refreshing}
            className="text-left text-xs font-medium text-red-300 transition hover:text-red-200 disabled:opacity-50"
          >
            Try again
          </button>
        </div>
      )}

      <section>
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-xs font-semibold uppercase tracking-[0.12em] text-zinc-500">
            Incident overview
          </h2>

          <span className="text-[10px] text-zinc-600">
            {loading ? "Loading workspace data" : "Workspace totals"}
          </span>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <StatCard
            title="Total incidents"
            value={loading ? "—" : String(incidents.length)}
            description="All recorded incidents"
            icon={AlertCircle}
            accent="bg-blue-400/10 text-blue-300"
          />

          <StatCard
            title="Active incidents"
            value={loading ? "—" : String(activeIncidents)}
            description="Open and investigating incidents"
            icon={Activity}
            accent="bg-red-400/10 text-red-300"
          />

          <StatCard
            title="Critical incidents"
            value={loading ? "—" : String(criticalIncidents)}
            description="Incidents marked as critical"
            icon={ShieldAlert}
            accent="bg-amber-400/10 text-amber-300"
          />

          <StatCard
            title="Resolved incidents"
            value={loading ? "—" : String(resolvedIncidents)}
            description="Resolved or closed incidents"
            icon={CheckCircle2}
            accent="bg-emerald-400/10 text-emerald-300"
          />
        </div>
      </section>

      {loading ? (
        <div className="grid gap-4 xl:grid-cols-[minmax(0,1.8fr)_minmax(300px,1fr)]">
          <div className="h-[360px] animate-pulse rounded-xl border border-white/[0.07] bg-[#14151b]" />
          <div className="h-[360px] animate-pulse rounded-xl border border-white/[0.07] bg-[#14151b]" />
        </div>
      ) : (
        <>
          <section className="grid gap-4 xl:grid-cols-[minmax(0,1.8fr)_minmax(300px,1fr)]">
            <IncidentTrend incidents={incidents} />
            <SeverityChart incidents={incidents} />
          </section>

          <section className="grid items-start gap-4 xl:grid-cols-[minmax(0,1.65fr)_minmax(320px,1fr)]">
            <RecentIncidents incidents={incidents} />
            <InvestigationActivity />
          </section>
        </>
      )}

      <section className="flex flex-col gap-3 rounded-xl border border-blue-400/10 bg-blue-400/[0.035] p-4 sm:flex-row sm:items-center">
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-blue-400/10 text-blue-300">
          <Clock3 size={18} />
        </div>

        <div className="flex-1">
          <p className="text-xs font-medium text-zinc-200">
            Stay ahead of your incidents
          </p>

          <p className="mt-1 text-[11px] leading-5 text-zinc-500">
            Review active incidents and investigate unusual service behavior
            before it affects your users.
          </p>
        </div>

        <Link
          to="/incidents"
          className="inline-flex shrink-0 items-center gap-1.5 text-xs font-medium text-blue-400 transition hover:text-blue-300"
        >
          Review incidents <Clock3 size={13} />
        </Link>
      </section>

      <p className="pb-2 text-center text-[10px] text-zinc-700">
        FaultLens Incident Intelligence
      </p>
    </div>
  );
}