import {
  Activity,
  AlertCircle,
  BrainCircuit,
  CheckCircle2,
  Clock3,
  Plus,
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

export default function Overview() {
  return (
    <div className="mx-auto w-full max-w-[1600px] space-y-7 p-5 md:p-8">
      <section className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <div className="mb-2 flex items-center gap-2">
            <span className="text-xs font-medium text-zinc-500">
              Sunday, December 27, 2026
            </span>
            <span className="h-1 w-1 rounded-full bg-zinc-700" />
            <span className="text-[10px] font-medium tracking-wide text-blue-400">
              WORKSPACE OVERVIEW
            </span>
          </div>

          <h1 className="text-2xl font-semibold tracking-tight text-white md:text-[28px]">
            Good afternoon
          </h1>
          <p className="mt-2 text-sm text-zinc-500">
            Here's what's happening across your incident workspace.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <span className="rounded-lg border border-amber-400/15 bg-amber-400/[0.06] px-3 py-2 text-[10px] font-medium text-amber-300">
            DEMO DATA
          </span>

          <Link
            to="/incidents"
            className="inline-flex items-center gap-2 rounded-lg bg-blue-500 px-3.5 py-2.5 text-xs font-semibold text-white shadow-lg shadow-blue-500/10 transition hover:bg-blue-400"
          >
            <Plus size={15} />
            New incident
          </Link>
        </div>
      </section>

      <section>
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-xs font-semibold uppercase tracking-[0.12em] text-zinc-500">
            Incident overview
          </h2>
          <span className="text-[10px] text-zinc-600">
            Compared with previous 30 days
          </span>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <StatCard
            title="Total incidents"
            value="128"
            change="12.4%"
            description="Compared with previous period"
            icon={AlertCircle}
            direction="up"
            sentiment="negative"
            accent="bg-blue-400/10 text-blue-300"
          />

          <StatCard
            title="Active incidents"
            value="12"
            change="8.2%"
            description="Fewer unresolved incidents"
            icon={Activity}
            direction="down"
            sentiment="positive"
            accent="bg-red-400/10 text-red-300"
          />

          <StatCard
            title="AI investigations"
            value="34"
            change="16.8%"
            description="Investigation runs completed"
            icon={BrainCircuit}
            direction="up"
            sentiment="positive"
            accent="bg-violet-400/10 text-violet-300"
          />

          <StatCard
            title="Resolved incidents"
            value="109"
            change="18.3%"
            description="Compared with previous period"
            icon={CheckCircle2}
            direction="up"
            sentiment="positive"
            accent="bg-emerald-400/10 text-emerald-300"
          />
        </div>
      </section>

      <section className="grid gap-4 xl:grid-cols-[minmax(0,1.8fr)_minmax(300px,1fr)]">
        <IncidentTrend />
        <SeverityChart />
      </section>

      <section className="grid items-start gap-4 xl:grid-cols-[minmax(0,1.65fr)_minmax(320px,1fr)]">
        <RecentIncidents />
        <InvestigationActivity />
      </section>

      <section className="flex flex-col gap-3 rounded-xl border border-blue-400/10 bg-blue-400/[0.035] p-4 sm:flex-row sm:items-center">
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-blue-400/10 text-blue-300">
          <ShieldAlert size={18} />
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
        FaultLens Incident Intelligence · Dashboard preview
      </p>
    </div>
  );
}
