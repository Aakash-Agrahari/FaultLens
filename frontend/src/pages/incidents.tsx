import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertCircle,
  ArrowDown,
  ArrowUpRight,
  CheckCircle2,
  Clock3,
  Filter,
  Plus,
  Search,
  X,
} from "lucide-react";

type Severity = "Critical" | "High" | "Medium" | "Low";
type Status = "Open" | "Investigating" | "Resolved";

interface Incident {
  id: string;
  title: string;
  service: string;
  severity: Severity;
  status: Status;
  createdAt: string;
  description: string;
}

const initialIncidents: Incident[] = [
  {
    id: "INC-1042",
    title: "Payment service returning 500 errors",
    service: "payment-api",
    severity: "Critical",
    status: "Investigating",
    createdAt: "8 min ago",
    description: "Increased HTTP 500 responses from the payment service.",
  },
  {
    id: "INC-1041",
    title: "Elevated latency in user authentication",
    service: "auth-service",
    severity: "High",
    status: "Open",
    createdAt: "24 min ago",
    description: "Authentication requests are experiencing increased latency.",
  },
  {
    id: "INC-1040",
    title: "Database connection pool exhausted",
    service: "postgres-primary",
    severity: "High",
    status: "Investigating",
    createdAt: "1 hour ago",
    description: "Database connections are reaching their configured limit.",
  },
  {
    id: "INC-1039",
    title: "Background worker processing delays",
    service: "job-worker",
    severity: "Medium",
    status: "Resolved",
    createdAt: "2 hours ago",
    description: "Background jobs experienced processing delays.",
  },
  {
    id: "INC-1038",
    title: "Increased API response times",
    service: "api-gateway",
    severity: "Low",
    status: "Resolved",
    createdAt: "4 hours ago",
    description: "API response times temporarily increased.",
  },
];

const severityStyles: Record<Severity, string> = {
  Critical: "bg-red-500/10 text-red-400 border-red-500/15",
  High: "bg-orange-500/10 text-orange-400 border-orange-500/15",
  Medium: "bg-amber-500/10 text-amber-400 border-amber-500/15",
  Low: "bg-blue-500/10 text-blue-400 border-blue-500/15",
};

const statusStyles: Record<Status, string> = {
  Open: "text-rose-400",
  Investigating: "text-violet-400",
  Resolved: "text-emerald-400",
};

export default function Incidents() {
  const navigate = useNavigate();  
  const [incidents, setIncidents] = useState(initialIncidents);
  const [search, setSearch] = useState("");
  const [severityFilter, setSeverityFilter] = useState("All");
  const [statusFilter, setStatusFilter] = useState("All");
  const [sortNewest, setSortNewest] = useState(true);
  const [showCreate, setShowCreate] = useState(false);

  const [newTitle, setNewTitle] = useState("");
  const [newService, setNewService] = useState("");
  const [newSeverity, setNewSeverity] = useState<Severity>("Medium");
  const [newDescription, setNewDescription] = useState("");

  const filteredIncidents = useMemo(() => {
    return incidents
      .filter((incident) => {
        const query = search.toLowerCase();

        const matchesSearch =
          incident.title.toLowerCase().includes(query) ||
          incident.id.toLowerCase().includes(query) ||
          incident.service.toLowerCase().includes(query);

        const matchesSeverity =
          severityFilter === "All" ||
          incident.severity === severityFilter;

        const matchesStatus =
          statusFilter === "All" ||
          incident.status === statusFilter;

        return matchesSearch && matchesSeverity && matchesStatus;
      })
      .sort((a, b) =>
        sortNewest
          ? b.id.localeCompare(a.id)
          : a.id.localeCompare(b.id),
      );
  }, [incidents, search, severityFilter, statusFilter, sortNewest]);

  const counts = {
    total: incidents.length,
    active: incidents.filter((i) => i.status !== "Resolved").length,
    critical: incidents.filter((i) => i.severity === "Critical").length,
    resolved: incidents.filter((i) => i.status === "Resolved").length,
  };

  function createIncident() {
    if (!newTitle.trim() || !newService.trim()) return;

    const incident: Incident = {
      id: `INC-${1043 + incidents.length - initialIncidents.length}`,
      title: newTitle.trim(),
      service: newService.trim(),
      severity: newSeverity,
      status: "Open",
      createdAt: "Just now",
      description: newDescription.trim(),
    };

    setIncidents((previous) => [incident, ...previous]);
    setShowCreate(false);
    setNewTitle("");
    setNewService("");
    setNewSeverity("Medium");
    setNewDescription("");
  }

  return (
    <div className="mx-auto w-full max-w-[1600px] space-y-7 px-6 py-8 md:px-9">
      <div className="flex flex-col justify-between gap-5 sm:flex-row sm:items-center">
        <div>
          <div className="mb-2 flex items-center gap-2">
            <span className="text-xs text-zinc-500">Workspace</span>
            <span className="text-zinc-700">/</span>
            <span className="text-xs text-blue-400">Incidents</span>
          </div>

          <h1 className="text-2xl font-semibold tracking-tight text-white">
            Incident management
          </h1>

          <p className="mt-2 text-sm text-zinc-500">
            Monitor, organize and investigate application incidents.
          </p>
        </div>

        <button
          onClick={() => setShowCreate(true)}
          className="flex items-center justify-center gap-2 rounded-lg bg-blue-500 px-4 py-2.5 text-sm font-medium text-white shadow-lg shadow-blue-500/10 transition hover:bg-blue-400"
        >
          <Plus size={16} />
          Create incident
        </button>
      </div>

      <div className="flex items-center gap-2">
        <span className="rounded-md border border-amber-500/20 bg-amber-500/10 px-2.5 py-1 text-[10px] font-semibold tracking-wide text-amber-400">
          DEMO DATA
        </span>
        <span className="text-xs text-zinc-500">
          Sample incidents for frontend development
        </span>
      </div>

      <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        {[
          { label: "Total incidents", value: counts.total, icon: AlertCircle, color: "text-blue-400" },
          { label: "Active incidents", value: counts.active, icon: Clock3, color: "text-rose-400" },
          { label: "Critical incidents", value: counts.critical, icon: AlertCircle, color: "text-red-400" },
          { label: "Resolved incidents", value: counts.resolved, icon: CheckCircle2, color: "text-emerald-400" },
        ].map((item) => {
          const Icon = item.icon;

          return (
            <div
              key={item.label}
              className="rounded-xl border border-white/[0.07] bg-[#14151b] p-4"
            >
              <div className="flex items-center justify-between">
                <p className="text-xs text-zinc-400">{item.label}</p>
                <Icon size={17} className={item.color} />
              </div>
              <p className="mt-4 text-2xl font-semibold text-white">
                {item.value}
              </p>
            </div>
          );
        })}
      </div>

      <div className="overflow-hidden rounded-xl border border-white/[0.07] bg-[#14151b]">
        <div className="flex flex-col gap-4 border-b border-white/[0.07] p-4 xl:flex-row xl:items-center xl:justify-between">
          <div>
            <h2 className="text-sm font-semibold text-white">
              All incidents
            </h2>
            <p className="mt-1 text-xs text-zinc-500">
              {filteredIncidents.length} incidents matching your filters
            </p>
          </div>

          <div className="flex flex-col gap-2 sm:flex-row">
            <div className="flex h-9 items-center gap-2 rounded-lg border border-white/[0.08] bg-white/[0.025] px-3 sm:w-64">
              <Search size={14} className="text-zinc-500" />
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search incidents..."
                className="w-full bg-transparent text-xs text-white outline-none placeholder:text-zinc-600"
              />
              {search && (
                <button onClick={() => setSearch("")} aria-label="Clear search">
                  <X size={13} className="text-zinc-500" />
                </button>
              )}
            </div>

            <select
              value={severityFilter}
              onChange={(e) => setSeverityFilter(e.target.value)}
              className="h-9 rounded-lg border border-white/[0.08] bg-[#1b1c23] px-3 text-xs text-zinc-300 outline-none"
            >
              <option value="All">All severities</option>
              <option value="Critical">Critical</option>
              <option value="High">High</option>
              <option value="Medium">Medium</option>
              <option value="Low">Low</option>
            </select>

            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="h-9 rounded-lg border border-white/[0.08] bg-[#1b1c23] px-3 text-xs text-zinc-300 outline-none"
            >
              <option value="All">All statuses</option>
              <option value="Open">Open</option>
              <option value="Investigating">Investigating</option>
              <option value="Resolved">Resolved</option>
            </select>

            <button
              onClick={() => setSortNewest((value) => !value)}
              className="flex h-9 items-center justify-center gap-2 rounded-lg border border-white/[0.08] px-3 text-xs text-zinc-400 transition hover:bg-white/[0.05]"
            >
              <Filter size={13} />
              {sortNewest ? <ArrowDown size={13} /> : <ArrowUpRight size={13} />}
              {sortNewest ? "Newest" : "Oldest"}
            </button>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full min-w-[760px] text-left">
            <thead>
              <tr className="border-b border-white/[0.06] text-[10px] font-semibold tracking-wider text-zinc-500">
                <th className="px-5 py-4">INCIDENT</th>
                <th className="px-4 py-4">SERVICE</th>
                <th className="px-4 py-4">SEVERITY</th>
                <th className="px-4 py-4">STATUS</th>
                <th className="px-4 py-4">CREATED</th>
                <th className="px-4 py-4"></th>
              </tr>
            </thead>

            <tbody>
              {filteredIncidents.map((incident) => (
                <tr
                    key={incident.id}
                    onClick={() =>
                        navigate(`/incidents/${incident.id}`, {
                        state: { incident },
                        })
                    }
                    tabIndex={0}
                    onKeyDown={(event) => {
                        if (event.key === "Enter") {
                        navigate(`/incidents/${incident.id}`, {
                            state: { incident },
                        });
                        }
                    }}
                    className="cursor-pointer border-b border-white/[0.045] transition hover:bg-blue-500/[0.035] focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-inset focus-visible:ring-blue-500"
                    >
                  <td className="px-5 py-4">
                    <p className="text-xs font-medium text-zinc-200">
                      {incident.title}
                    </p>
                    <p className="mt-1 text-[10px] text-zinc-600">
                      {incident.id}
                    </p>
                  </td>

                  <td className="px-4 py-4 text-xs text-zinc-400">
                    {incident.service}
                  </td>

                  <td className="px-4 py-4">
                    <span className={`rounded-md border px-2 py-1 text-[10px] font-medium ${severityStyles[incident.severity]}`}>
                      {incident.severity}
                    </span>
                  </td>

                  <td className="px-4 py-4">
                    <span className={`text-xs font-medium ${statusStyles[incident.status]}`}>
                      {incident.status}
                    </span>
                  </td>

                  <td className="px-4 py-4 text-xs text-zinc-500">
                    {incident.createdAt}
                  </td>

                  <td className="px-4 py-4">
                    <button
                        onClick={(event) => {
                        event.stopPropagation();
                        navigate(`/incidents/${incident.id}`, {
                            state: { incident },
                        });
                        }}
                        title="View incident details"
                        aria-label={`View details for ${incident.id}`}
                        className="rounded-md p-2 text-zinc-500 hover:bg-white/[0.06] hover:text-blue-400"
                    >
                        <ArrowUpRight size={15} />
                    </button>
                    </td>
                </tr>
              ))}

              {filteredIncidents.length === 0 && (
                <tr>
                  <td colSpan={6} className="px-5 py-16 text-center">
                    <Search className="mx-auto mb-3 text-zinc-600" size={22} />
                    <p className="text-sm text-zinc-300">No incidents found</p>
                    <p className="mt-1 text-xs text-zinc-500">
                      Try changing your search or filters.
                    </p>
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {showCreate && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
          <div className="w-full max-w-lg rounded-2xl border border-white/10 bg-[#17181f] p-6 shadow-2xl">
            <div className="mb-6 flex items-center justify-between">
              <div>
                <h2 className="text-lg font-semibold text-white">
                  Create incident
                </h2>
                <p className="mt-1 text-xs text-zinc-500">
                  Add a sample incident to the development workspace.
                </p>
              </div>

              <button
                onClick={() => setShowCreate(false)}
                className="rounded-lg p-2 text-zinc-400 hover:bg-white/[0.06]"
                aria-label="Close dialog"
              >
                <X size={18} />
              </button>
            </div>

            <div className="space-y-4">
              <div>
                <label className="mb-2 block text-xs text-zinc-400">
                  Incident title
                </label>
                <input
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  placeholder="e.g. Payment service unavailable"
                  className="w-full rounded-lg border border-white/10 bg-white/[0.03] px-3 py-2.5 text-sm text-white outline-none focus:border-blue-500"
                />
              </div>

              <div>
                <label className="mb-2 block text-xs text-zinc-400">
                  Affected service
                </label>
                <input
                  value={newService}
                  onChange={(e) => setNewService(e.target.value)}
                  placeholder="e.g. payment-api"
                  className="w-full rounded-lg border border-white/10 bg-white/[0.03] px-3 py-2.5 text-sm text-white outline-none focus:border-blue-500"
                />
              </div>

              <div>
                <label className="mb-2 block text-xs text-zinc-400">
                  Severity
                </label>
                <select
                  value={newSeverity}
                  onChange={(e) => setNewSeverity(e.target.value as Severity)}
                  className="w-full rounded-lg border border-white/10 bg-[#20212a] px-3 py-2.5 text-sm text-white outline-none"
                >
                  <option value="Critical">Critical</option>
                  <option value="High">High</option>
                  <option value="Medium">Medium</option>
                  <option value="Low">Low</option>
                </select>
              </div>

              <div>
                <label className="mb-2 block text-xs text-zinc-400">
                  Description
                </label>
                <textarea
                  value={newDescription}
                  onChange={(e) => setNewDescription(e.target.value)}
                  rows={3}
                  placeholder="Describe the incident..."
                  className="w-full resize-none rounded-lg border border-white/10 bg-white/[0.03] px-3 py-2.5 text-sm text-white outline-none focus:border-blue-500"
                />
              </div>
            </div>

            <div className="mt-6 flex justify-end gap-3">
              <button
                onClick={() => setShowCreate(false)}
                className="rounded-lg border border-white/10 px-4 py-2.5 text-xs text-zinc-300 hover:bg-white/[0.05]"
              >
                Cancel
              </button>
              <button
                onClick={createIncident}
                disabled={!newTitle.trim() || !newService.trim()}
                className="rounded-lg bg-blue-500 px-4 py-2.5 text-xs font-medium text-white transition hover:bg-blue-400 disabled:cursor-not-allowed disabled:opacity-40"
              >
                Create incident
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
