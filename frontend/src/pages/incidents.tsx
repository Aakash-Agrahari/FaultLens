import { useCallback, useEffect, useMemo, useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertCircle,
  ArrowDown,
  ArrowUpRight,
  CheckCircle2,
  Clock3,
  Filter,
  Plus,
  RefreshCw,
  Search,
  X,
} from "lucide-react";
import axios from "axios";
import { incidentsService } from "@/services/incidents.service";
import type {
  Incident,
  IncidentSeverity,
  IncidentStatus,
} from "@/types/api";

const severityStyles: Record<IncidentSeverity, string> = {
  critical: "bg-red-500/10 text-red-400 border-red-500/15",
  high: "bg-orange-500/10 text-orange-400 border-orange-500/15",
  medium: "bg-amber-500/10 text-amber-400 border-amber-500/15",
  low: "bg-blue-500/10 text-blue-400 border-blue-500/15",
};

const statusStyles: Record<IncidentStatus, string> = {
  open: "text-rose-400",
  investigating: "text-violet-400",
  resolved: "text-emerald-400",
  closed: "text-zinc-400",
};

function formatDate(value: string) {
  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "Unknown";
  }

  return date.toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function getErrorMessage(error: unknown) {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail;

    if (typeof detail === "string") {
      return detail;
    }

    if (!error.response) {
      return "Unable to connect to the FaultLens backend. Check that the server is running.";
    }
  }

  return "Something went wrong. Please try again.";
}

export default function Incidents() {
  const navigate = useNavigate();

  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [loading, setLoading] = useState(true);
  const [pageError, setPageError] = useState("");
  const [creating, setCreating] = useState(false);

  const [search, setSearch] = useState("");
  const [severityFilter, setSeverityFilter] = useState("All");
  const [statusFilter, setStatusFilter] = useState("All");
  const [sortNewest, setSortNewest] = useState(true);

  const [showCreate, setShowCreate] = useState(false);
  const [newTitle, setNewTitle] = useState("");
  const [newSeverity, setNewSeverity] =
    useState<IncidentSeverity>("medium");
  const [newDescription, setNewDescription] = useState("");
  const [createError, setCreateError] = useState("");

  const loadIncidents = useCallback(async () => {
    setLoading(true);
    setPageError("");

    try {
      const data = await incidentsService.getAll();
      setIncidents(data);
    } catch (error) {
      setPageError(getErrorMessage(error));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadIncidents();
  }, [loadIncidents]);

  const filteredIncidents = useMemo(() => {
    return incidents
      .filter((incident) => {
        const query = search.toLowerCase();

        const matchesSearch =
          incident.title.toLowerCase().includes(query) ||
          incident.id.toLowerCase().includes(query) ||
          incident.description.toLowerCase().includes(query);

        const matchesSeverity =
          severityFilter === "All" ||
          incident.severity === severityFilter;

        const matchesStatus =
          statusFilter === "All" ||
          incident.status === statusFilter;

        return matchesSearch && matchesSeverity && matchesStatus;
      })
      .sort((a, b) => {
        const difference =
          new Date(b.created_at).getTime() -
          new Date(a.created_at).getTime();

        return sortNewest ? difference : -difference;
      });
  }, [incidents, search, severityFilter, statusFilter, sortNewest]);

  const counts = {
    total: incidents.length,
    active: incidents.filter(
      (incident) =>
        incident.status !== "resolved" && incident.status !== "closed",
    ).length,
    critical: incidents.filter(
      (incident) => incident.severity === "critical",
    ).length,
    resolved: incidents.filter(
      (incident) =>
        incident.status === "resolved" || incident.status === "closed",
    ).length,
  };

  const hasActiveFilters =
    search.trim() !== "" ||
    severityFilter !== "All" ||
    statusFilter !== "All";

  function clearFilters() {
    setSearch("");
    setSeverityFilter("All");
    setStatusFilter("All");
  }

  async function createIncident(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setCreateError("");

    if (!newTitle.trim()) {
      setCreateError("Please enter an incident title.");
      return;
    }

    setCreating(true);

    try {
      const createdIncident = await incidentsService.create({
        title: newTitle.trim(),
        description: newDescription.trim(),
        severity: newSeverity,
      });

      setIncidents((previous) => [createdIncident, ...previous]);
      window.dispatchEvent(new Event("faultlens:incidents-updated"));
      setShowCreate(false);
      setNewTitle("");
      setNewDescription("");
      setNewSeverity("medium");
    } catch (error) {
      setCreateError(getErrorMessage(error));
    } finally {
      setCreating(false);
    }
  }

  function openIncident(incident: Incident) {
    navigate(`/incidents/${incident.id}`);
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

        <div className="flex items-center gap-2">
          <button
            onClick={() => void loadIncidents()}
            disabled={loading}
            className="flex items-center justify-center gap-2 rounded-lg border border-white/10 px-3 py-2.5 text-sm text-zinc-400 transition hover:bg-white/[0.05] hover:text-white disabled:opacity-50"
          >
            <RefreshCw size={15} className={loading ? "animate-spin" : ""} />
            Refresh
          </button>

          <button
            onClick={() => {
              setCreateError("");
              setShowCreate(true);
            }}
            className="flex items-center justify-center gap-2 rounded-lg bg-blue-500 px-4 py-2.5 text-sm font-medium text-white shadow-lg shadow-blue-500/10 transition hover:bg-blue-400"
          >
            <Plus size={16} />
            Create incident
          </button>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-3 xl:grid-cols-4">
        {[
          {
            label: "Total incidents",
            value: counts.total,
            icon: AlertCircle,
            color: "text-blue-400",
          },
          {
            label: "Active incidents",
            value: counts.active,
            icon: Clock3,
            color: "text-rose-400",
          },
          {
            label: "Critical incidents",
            value: counts.critical,
            icon: AlertCircle,
            color: "text-red-400",
          },
          {
            label: "Resolved incidents",
            value: counts.resolved,
            icon: CheckCircle2,
            color: "text-emerald-400",
          },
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
                {loading ? "—" : item.value}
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
              {loading
                ? "Loading incidents..."
                : `${filteredIncidents.length} incidents matching your filters`}
            </p>
          </div>

          <div className="flex flex-col gap-2 sm:flex-row">
            <div className="flex h-9 items-center gap-2 rounded-lg border border-white/[0.08] bg-white/[0.025] px-3 sm:w-64">
              <Search size={14} className="text-zinc-500" />

              <input
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder="Search incidents..."
                className="w-full bg-transparent text-xs text-white outline-none placeholder:text-zinc-600"
              />

              {search && (
                <button
                  onClick={() => setSearch("")}
                  aria-label="Clear search"
                >
                  <X size={13} className="text-zinc-500" />
                </button>
              )}
            </div>

            <select
              value={severityFilter}
              onChange={(event) => setSeverityFilter(event.target.value)}
              className="h-9 rounded-lg border border-white/[0.08] bg-[#1b1c23] px-3 text-xs text-zinc-300 outline-none"
            >
              <option value="All">All severities</option>
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </select>

            <select
              value={statusFilter}
              onChange={(event) => setStatusFilter(event.target.value)}
              className="h-9 rounded-lg border border-white/[0.08] bg-[#1b1c23] px-3 text-xs text-zinc-300 outline-none"
            >
              <option value="All">All statuses</option>
              <option value="open">Open</option>
              <option value="investigating">Investigating</option>
              <option value="resolved">Resolved</option>
              <option value="closed">Closed</option>
            </select>

            <button
              onClick={() => setSortNewest((value) => !value)}
              className="flex h-9 items-center justify-center gap-2 rounded-lg border border-white/[0.08] px-3 text-xs text-zinc-400 transition hover:bg-white/[0.05]"
            >
              <Filter size={13} />
              {sortNewest ? <ArrowDown size={13} /> : <ArrowUpRight size={13} />}
              {sortNewest ? "Newest" : "Oldest"}
            </button>

            {hasActiveFilters && (
              <button
                type="button"
                onClick={clearFilters}
                className="flex h-9 items-center justify-center gap-1.5 rounded-lg border border-blue-400/15 bg-blue-400/[0.06] px-3 text-xs font-medium text-blue-300 transition hover:bg-blue-400/10"
              >
                <X size={13} />
                Clear filters
              </button>
            )}
          </div>
        </div>

        {hasActiveFilters && (
          <div className="flex flex-wrap items-center gap-2 border-b border-white/[0.06] px-4 py-3">
            <span className="mr-1 text-[10px] text-zinc-500">
              ACTIVE FILTERS
            </span>

            {search.trim() && (
              <span className="inline-flex items-center gap-1.5 rounded-md border border-white/[0.08] bg-white/[0.035] px-2 py-1 text-[10px] text-zinc-300">
                Search: {search.trim()}
                <button
                  type="button"
                  onClick={() => setSearch("")}
                  aria-label="Remove search filter"
                  className="text-zinc-500 hover:text-white"
                >
                  <X size={11} />
                </button>
              </span>
            )}

            {severityFilter !== "All" && (
              <span className="inline-flex items-center gap-1.5 rounded-md border border-white/[0.08] bg-white/[0.035] px-2 py-1 text-[10px] text-zinc-300">
                Severity: {severityFilter}
                <button
                  type="button"
                  onClick={() => setSeverityFilter("All")}
                  aria-label="Remove severity filter"
                  className="text-zinc-500 hover:text-white"
                >
                  <X size={11} />
                </button>
              </span>
            )}

            {statusFilter !== "All" && (
              <span className="inline-flex items-center gap-1.5 rounded-md border border-white/[0.08] bg-white/[0.035] px-2 py-1 text-[10px] text-zinc-300">
                Status: {statusFilter}
                <button
                  type="button"
                  onClick={() => setStatusFilter("All")}
                  aria-label="Remove status filter"
                  className="text-zinc-500 hover:text-white"
                >
                  <X size={11} />
                </button>
              </span>
            )}
          </div>
        )}

        <div className="overflow-x-auto">
          <table className="w-full min-w-[760px] text-left">
            <thead>
              <tr className="border-b border-white/[0.06] text-[10px] font-semibold tracking-wider text-zinc-500">
                <th className="px-5 py-4">INCIDENT</th>
                <th className="px-4 py-4">DESCRIPTION</th>
                <th className="px-4 py-4">SEVERITY</th>
                <th className="px-4 py-4">STATUS</th>
                <th className="px-4 py-4">CREATED</th>
                <th className="px-4 py-4"></th>
              </tr>
            </thead>

            <tbody>
              {loading &&
                Array.from({ length: 4 }).map((_, index) => (
                  <tr
                    key={index}
                    className="border-b border-white/[0.045]"
                  >
                    {Array.from({ length: 6 }).map((__, cellIndex) => (
                      <td key={cellIndex} className="px-4 py-5">
                        <div className="h-3 w-20 animate-pulse rounded bg-white/[0.06]" />
                      </td>
                    ))}
                  </tr>
                ))}

              {!loading &&
                !pageError &&
                filteredIncidents.map((incident) => (
                  <tr
                    key={incident.id}
                    onClick={() => openIncident(incident)}
                    tabIndex={0}
                    onKeyDown={(event) => {
                      if (event.key === "Enter") {
                        openIncident(incident);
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

                    <td className="max-w-[280px] px-4 py-4">
                      <p className="truncate text-xs text-zinc-400">
                        {incident.description || "No description provided"}
                      </p>
                    </td>

                    <td className="px-4 py-4">
                      <span
                        className={`rounded-md border px-2 py-1 text-[10px] font-medium ${severityStyles[incident.severity]}`}
                      >
                        {incident.severity}
                      </span>
                    </td>

                    <td className="px-4 py-4">
                      <span
                        className={`text-xs font-medium ${statusStyles[incident.status]}`}
                      >
                        {incident.status}
                      </span>
                    </td>

                    <td className="whitespace-nowrap px-4 py-4 text-xs text-zinc-500">
                      {formatDate(incident.created_at)}
                    </td>

                    <td className="px-4 py-4">
                      <button
                        onClick={(event) => {
                          event.stopPropagation();
                          openIncident(incident);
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

              {!loading && pageError && (
                <tr>
                  <td colSpan={6} className="px-5 py-16 text-center">
                    <AlertCircle
                      className="mx-auto mb-3 text-red-400"
                      size={23}
                    />
                    <p className="text-sm text-zinc-300">
                      Unable to load incidents
                    </p>
                    <p className="mx-auto mt-2 max-w-md text-xs text-zinc-500">
                      {pageError}
                    </p>
                    <button
                      onClick={() => void loadIncidents()}
                      className="mt-4 rounded-lg border border-white/10 px-4 py-2 text-xs text-zinc-300 transition hover:bg-white/[0.05]"
                    >
                      Try again
                    </button>
                  </td>
                </tr>
              )}

              {!loading && !pageError && filteredIncidents.length === 0 && (
                <tr>
                  <td colSpan={6} className="px-5 py-16 text-center">
                    <Search
                      className="mx-auto mb-3 text-zinc-600"
                      size={22}
                    />
                    <p className="text-sm text-zinc-300">
                      {incidents.length === 0
                        ? "No incidents yet"
                        : "No incidents found"}
                    </p>
                    <p className="mt-1 text-xs text-zinc-500">
                      {incidents.length === 0
                        ? "Incidents created in your workspace will appear here."
                        : "Try changing your search or filters."}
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
          <form
            onSubmit={createIncident}
            className="w-full max-w-lg rounded-2xl border border-white/10 bg-[#17181f] p-6 shadow-2xl"
          >
            <div className="mb-6 flex items-center justify-between">
              <div>
                <h2 className="text-lg font-semibold text-white">
                  Create incident
                </h2>
                <p className="mt-1 text-xs text-zinc-500">
                  Create an incident in your FaultLens workspace.
                </p>
              </div>

              <button
                type="button"
                onClick={() => setShowCreate(false)}
                className="rounded-lg p-2 text-zinc-400 hover:bg-white/[0.06]"
                aria-label="Close dialog"
              >
                <X size={18} />
              </button>
            </div>

            <div className="space-y-4">
              <div>
                <label
                  htmlFor="incident-title"
                  className="mb-2 block text-xs text-zinc-400"
                >
                  Incident title
                </label>
                <input
                  id="incident-title"
                  value={newTitle}
                  onChange={(event) => setNewTitle(event.target.value)}
                  placeholder="e.g. Payment service unavailable"
                  required
                  className="w-full rounded-lg border border-white/10 bg-white/[0.03] px-3 py-2.5 text-sm text-white outline-none focus:border-blue-500"
                />
              </div>

              <div>
                <label
                  htmlFor="incident-severity"
                  className="mb-2 block text-xs text-zinc-400"
                >
                  Severity
                </label>
                <select
                  id="incident-severity"
                  value={newSeverity}
                  onChange={(event) =>
                    setNewSeverity(event.target.value as IncidentSeverity)
                  }
                  className="w-full rounded-lg border border-white/10 bg-[#20212a] px-3 py-2.5 text-sm text-white outline-none"
                >
                  <option value="critical">Critical</option>
                  <option value="high">High</option>
                  <option value="medium">Medium</option>
                  <option value="low">Low</option>
                </select>
              </div>

              <div>
                <label
                  htmlFor="incident-description"
                  className="mb-2 block text-xs text-zinc-400"
                >
                  Description
                </label>
                <textarea
                  id="incident-description"
                  value={newDescription}
                  onChange={(event) => setNewDescription(event.target.value)}
                  rows={3}
                  placeholder="Describe the incident..."
                  className="w-full resize-none rounded-lg border border-white/10 bg-white/[0.03] px-3 py-2.5 text-sm text-white outline-none focus:border-blue-500"
                />
              </div>
            </div>

            {createError && (
              <p
                role="alert"
                className="mt-4 rounded-lg border border-red-500/20 bg-red-500/10 px-3 py-2.5 text-xs text-red-400"
              >
                {createError}
              </p>
            )}

            <div className="mt-6 flex justify-end gap-3">
              <button
                type="button"
                onClick={() => setShowCreate(false)}
                disabled={creating}
                className="rounded-lg border border-white/10 px-4 py-2.5 text-xs text-zinc-300 hover:bg-white/[0.05]"
              >
                Cancel
              </button>

              <button
                type="submit"
                disabled={creating || !newTitle.trim()}
                className="rounded-lg bg-blue-500 px-4 py-2.5 text-xs font-medium text-white transition hover:bg-blue-400 disabled:cursor-not-allowed disabled:opacity-40"
              >
                {creating ? "Creating..." : "Create incident"}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}