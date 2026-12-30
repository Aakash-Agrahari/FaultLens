import {
  ArrowUpRight,
  CheckCircle2,
  CircleDot,
} from "lucide-react";
import { Link } from "react-router-dom";
import type { Incident } from "@/types/api";

interface RecentIncidentsProps {
  incidents: Incident[];
}

const severityStyles: Record<string, string> = {
  critical: "bg-red-400/10 text-red-400",
  high: "bg-orange-400/10 text-orange-400",
  medium: "bg-amber-400/10 text-amber-400",
  low: "bg-blue-400/10 text-blue-400",
};

const statusStyles: Record<string, string> = {
  investigating: "text-violet-300",
  open: "text-red-300",
  resolved: "text-emerald-300",
  closed: "text-zinc-400",
};

function formatRelativeTime(value: string): string {
  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return "Unknown";

  const difference = Date.now() - date.getTime();
  const minutes = Math.max(0, Math.floor(difference / 60000));

  if (minutes < 1) return "Just now";
  if (minutes < 60) return `${minutes} min ago`;

  const hours = Math.floor(minutes / 60);

  if (hours < 24) return `${hours} hr ago`;

  const days = Math.floor(hours / 24);

  if (days < 30) return `${days} days ago`;

  return date.toLocaleDateString();
}

export function RecentIncidents({
  incidents,
}: RecentIncidentsProps) {
  const recentIncidents = [...incidents]
    .sort(
      (a, b) =>
        new Date(b.created_at).getTime() -
        new Date(a.created_at).getTime(),
    )
    .slice(0, 5);

  return (
    <section className="min-w-0 rounded-xl border border-white/[0.07] bg-[#14151b]">
      <div className="flex items-center justify-between border-b border-white/[0.06] px-5 py-4">
        <div>
          <h3 className="text-sm font-semibold text-zinc-100">
            Recent incidents
          </h3>
          <p className="mt-1 text-xs text-zinc-500">
            Latest incidents across your workspace
          </p>
        </div>

        <Link
          to="/incidents"
          className="flex items-center gap-1 text-xs font-medium text-blue-400 transition hover:text-blue-300"
        >
          View all <ArrowUpRight size={13} />
        </Link>
      </div>

      {recentIncidents.length === 0 ? (
        <div className="px-5 py-12 text-center">
          <p className="text-sm text-zinc-400">No incidents yet</p>
          <p className="mt-1 text-xs text-zinc-600">
            Incidents will appear here when they are created.
          </p>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[560px] text-left">
            <thead>
              <tr className="border-b border-white/[0.05] text-[10px] font-medium uppercase tracking-wider text-zinc-600">
                <th className="px-5 py-3">Incident</th>
                <th className="px-4 py-3">Severity</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-5 py-3 text-right">Created</th>
              </tr>
            </thead>

            <tbody>
              {recentIncidents.map((incident) => (
                <tr
                  key={incident.id}
                  className="border-b border-white/[0.04] transition hover:bg-white/[0.02] last:border-0"
                >
                  <td className="px-5 py-3.5">
                    <Link
                      to={`/incidents/${incident.id}`}
                      className="group block"
                    >
                      <span className="text-[12px] font-medium text-zinc-200 transition group-hover:text-blue-300">
                        {incident.title}
                      </span>

                      <span className="mt-1 block text-[10px] text-zinc-600">
                        {incident.id}
                      </span>
                    </Link>
                  </td>

                  <td className="px-4 py-3.5">
                    <span
                      className={`rounded-md px-2 py-1 text-[10px] font-medium ${severityStyles[incident.severity] ?? "bg-zinc-400/10 text-zinc-400"}`}
                    >
                      {incident.severity}
                    </span>
                  </td>

                  <td className="px-4 py-3.5">
                    <span
                      className={`inline-flex items-center gap-1.5 text-[11px] ${statusStyles[incident.status] ?? "text-zinc-400"}`}
                    >
                      {incident.status === "resolved" ||
                      incident.status === "closed" ? (
                        <CheckCircle2 size={12} />
                      ) : (
                        <CircleDot size={12} />
                      )}

                      {incident.status}
                    </span>
                  </td>

                  <td className="px-5 py-3.5 text-right text-[11px] text-zinc-500">
                    {formatRelativeTime(incident.created_at)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

export function InvestigationActivity() {
  return (
    <section className="rounded-xl border border-white/[0.07] bg-[#14151b]">
      <div className="border-b border-white/[0.06] px-5 py-4">
        <h3 className="text-sm font-semibold text-zinc-100">
          Recent activity
        </h3>

        <p className="mt-1 text-xs text-zinc-500">
          Investigation and workspace events
        </p>
      </div>

      <div className="flex min-h-[220px] flex-col items-center justify-center px-5 text-center">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-white/[0.04] text-zinc-500">
          <CircleDot size={18} />
        </div>

        <p className="mt-3 text-xs font-medium text-zinc-300">
          No activity to display
        </p>

        <p className="mt-1 max-w-[240px] text-[11px] leading-5 text-zinc-500">
          Investigation and workspace activity will appear here when the
          activity feed is connected.
        </p>
      </div>
    </section>
  );
}