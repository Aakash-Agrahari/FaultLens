import {
  ArrowUpRight,
  BrainCircuit,
  CheckCircle2,
  CircleDot,
  Clock3,
  FileSearch,
  ShieldAlert,
  UserRound,
} from "lucide-react";
import { Link } from "react-router-dom";

const incidents = [
  {
    id: "INC-1042",
    title: "Payment service returning 500 errors",
    service: "payment-api",
    severity: "Critical",
    status: "Investigating",
    time: "8 min ago",
  },
  {
    id: "INC-1041",
    title: "Elevated latency in user authentication",
    service: "auth-service",
    severity: "High",
    status: "Open",
    time: "24 min ago",
  },
  {
    id: "INC-1040",
    title: "Database connection pool exhausted",
    service: "postgres-primary",
    severity: "High",
    status: "Investigating",
    time: "1 hour ago",
  },
  {
    id: "INC-1039",
    title: "Background worker processing delays",
    service: "job-worker",
    severity: "Medium",
    status: "Resolved",
    time: "2 hours ago",
  },
  {
    id: "INC-1038",
    title: "Increased API response times",
    service: "api-gateway",
    severity: "Low",
    status: "Resolved",
    time: "4 hours ago",
  },
];

const severityStyles: Record<string, string> = {
  Critical: "bg-red-400/10 text-red-400",
  High: "bg-orange-400/10 text-orange-400",
  Medium: "bg-amber-400/10 text-amber-400",
  Low: "bg-blue-400/10 text-blue-400",
};

const statusStyles: Record<string, string> = {
  Investigating: "text-violet-300",
  Open: "text-red-300",
  Resolved: "text-emerald-300",
};

export function RecentIncidents() {
  return (
    <section className="min-w-0 rounded-xl border border-white/[0.07] bg-[#14151b]">
      <div className="flex items-center justify-between border-b border-white/[0.06] px-5 py-4">
        <div>
          <h3 className="text-sm font-semibold text-zinc-100">
            Recent incidents
          </h3>
          <p className="mt-1 text-xs text-zinc-500">
            Latest activity across your workspace
          </p>
        </div>

        <Link
          to="/incidents"
          className="flex items-center gap-1 text-xs font-medium text-blue-400 transition hover:text-blue-300"
        >
          View all <ArrowUpRight size={13} />
        </Link>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full min-w-[680px] text-left">
          <thead>
            <tr className="border-b border-white/[0.05] text-[10px] font-medium uppercase tracking-wider text-zinc-600">
              <th className="px-5 py-3">Incident</th>
              <th className="px-4 py-3">Severity</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-5 py-3 text-right">Created</th>
            </tr>
          </thead>

          <tbody>
            {incidents.map((incident) => (
              <tr
                key={incident.id}
                className="border-b border-white/[0.04] transition hover:bg-white/[0.02] last:border-0"
              >
                <td className="px-5 py-3.5">
                  <Link
                    to="/incidents"
                    className="group block"
                  >
                    <span className="text-[12px] font-medium text-zinc-200 transition group-hover:text-blue-300">
                      {incident.title}
                    </span>
                    <span className="mt-1 block text-[10px] text-zinc-600">
                      {incident.id} · {incident.service}
                    </span>
                  </Link>
                </td>

                <td className="px-4 py-3.5">
                  <span
                    className={`rounded-md px-2 py-1 text-[10px] font-medium ${severityStyles[incident.severity]}`}
                  >
                    {incident.severity}
                  </span>
                </td>

                <td className="px-4 py-3.5">
                  <span className={`inline-flex items-center gap-1.5 text-[11px] ${statusStyles[incident.status]}`}>
                    {incident.status === "Resolved" ? (
                      <CheckCircle2 size={12} />
                    ) : (
                      <CircleDot size={12} />
                    )}
                    {incident.status}
                  </span>
                </td>

                <td className="px-5 py-3.5 text-right text-[11px] text-zinc-500">
                  {incident.time}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

const activities = [
  {
    icon: BrainCircuit,
    color: "bg-violet-400/10 text-violet-300",
    title: "Root cause analysis completed",
    description: "Payment service · INC-1042",
    time: "5 min ago",
    status: "Completed",
  },
  {
    icon: FileSearch,
    color: "bg-blue-400/10 text-blue-300",
    title: "Log analysis performed",
    description: "Auth service · INC-1041",
    time: "18 min ago",
    status: "Completed",
  },
  {
    icon: ShieldAlert,
    color: "bg-amber-400/10 text-amber-300",
    title: "Approval requested",
    description: "Database recovery · INC-1040",
    time: "42 min ago",
    status: "Pending",
  },
  {
    icon: UserRound,
    color: "bg-emerald-400/10 text-emerald-300",
    title: "Incident marked as resolved",
    description: "Background worker · INC-1039",
    time: "2 hours ago",
    status: "Completed",
  },
];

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

      <div className="p-5">
        <div className="space-y-5">
          {activities.map((activity, index) => {
            const Icon = activity.icon;

            return (
              <div key={index} className="flex gap-3">
                <div className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg ${activity.color}`}>
                  <Icon size={15} />
                </div>

                <div className="min-w-0 flex-1">
                  <div className="flex items-start justify-between gap-2">
                    <p className="text-xs font-medium leading-5 text-zinc-200">
                      {activity.title}
                    </p>
                  </div>
                  <p className="mt-0.5 text-[10px] text-zinc-500">
                    {activity.description}
                  </p>
                  <div className="mt-2 flex items-center gap-1.5">
                    <Clock3 size={10} className="text-zinc-600" />
                    <span className="text-[10px] text-zinc-600">
                      {activity.time}
                    </span>
                    <span className="mx-1 text-zinc-700">·</span>
                    <span className={`text-[10px] ${
                      activity.status === "Pending"
                        ? "text-amber-400"
                        : "text-emerald-400"
                    }`}>
                      {activity.status}
                    </span>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
