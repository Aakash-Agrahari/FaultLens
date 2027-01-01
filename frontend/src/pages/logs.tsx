import { useEffect, useMemo, useRef, useState } from "react";
import {
  Activity,
  AlertCircle,
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Clock3,
  FileText,
  Filter,
  RefreshCw,
  Search,
  Upload,
  X,
} from "lucide-react";
import { incidentsService } from "@/services/incidents.service";
import { logsService } from "@/services/logs.service";
import type {
  Incident,
  LogEntry,
  LogSummary,
} from "@/types/api";

const severityStyles: Record<string, string> = {
  critical: "border-red-500/20 bg-red-500/10 text-red-400",
  error: "border-red-500/20 bg-red-500/10 text-red-400",
  fatal: "border-red-500/20 bg-red-500/10 text-red-400",
  warning: "border-amber-500/20 bg-amber-500/10 text-amber-400",
  warn: "border-amber-500/20 bg-amber-500/10 text-amber-400",
  info: "border-blue-500/20 bg-blue-500/10 text-blue-400",
  debug: "border-zinc-500/20 bg-zinc-500/10 text-zinc-400",
};

function formatDate(value: string | null) {
  if (!value) return "Timestamp unavailable";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return "Invalid timestamp";
  }

  return date.toLocaleString();
}

function getErrorMessage(error: unknown) {
  const value = error as {
    response?: { data?: { detail?: string } };
    message?: string;
  };

  return (
    value.response?.data?.detail ||
    value.message ||
    "Something went wrong. Please try again."
  );
}

export default function Logs() {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [selectedIncident, setSelectedIncident] = useState("");
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [summary, setSummary] = useState<LogSummary | null>(null);

  const [search, setSearch] = useState("");
  const [levelFilter, setLevelFilter] = useState("all");
  const [sourceFilter, setSourceFilter] = useState("all");
  const [expandedLogId, setExpandedLogId] = useState<
    LogEntry["id"] | null
  >(null);

  const [incidentsLoading, setIncidentsLoading] = useState(true);
  const [logsLoading, setLogsLoading] = useState(false);
  const [uploading, setUploading] = useState(false);

  const [error, setError] = useState("");
  const [uploadMessage, setUploadMessage] = useState("");

  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    let active = true;

    async function loadIncidents() {
      try {
        setIncidentsLoading(true);

        const data = await incidentsService.getAll();

        if (!active) return;

        setIncidents(data);

        if (data.length > 0) {
          setSelectedIncident(data[0].id);
        }
      } catch (err) {
        if (active) {
          setError(getErrorMessage(err));
        }
      } finally {
        if (active) {
          setIncidentsLoading(false);
        }
      }
    }

    void loadIncidents();

    return () => {
      active = false;
    };
  }, []);

  async function loadLogs(incidentId: string) {
    if (!incidentId) return;

    setLogsLoading(true);
    setError("");
    setUploadMessage("");
    setExpandedLogId(null);

    try {
      const [logData, summaryData] = await Promise.all([
        logsService.getAll(incidentId),
        logsService.getSummary(incidentId),
      ]);

      setLogs(logData);
      setSummary(summaryData);
    } catch (err) {
      setError(getErrorMessage(err));
      setLogs([]);
      setSummary(null);
    } finally {
      setLogsLoading(false);
    }
  }

  useEffect(() => {
    if (selectedIncident) {
      void loadLogs(selectedIncident);
    } else {
      setLogs([]);
      setSummary(null);
    }
  }, [selectedIncident]);

  const filteredLogs = useMemo(() => {
    const query = search.trim().toLowerCase();

    return logs.filter((log) => {
      const message = String(log.message ?? "").toLowerCase();
      const source = String(log.source_file ?? "").toLowerCase();
      const level = String(log.level ?? "").toLowerCase();

      const matchesSearch =
        !query ||
        message.includes(query) ||
        source.includes(query) ||
        level.includes(query);

      const matchesLevel =
        levelFilter === "all" || level === levelFilter;

      const matchesSource =
        sourceFilter === "all" || source === sourceFilter;

      return matchesSearch && matchesLevel && matchesSource;
    });
  }, [logs, search, levelFilter, sourceFilter]);

  const availableLevels = useMemo(
    () =>
      [...new Set(logs.map((log) => log.level.toLowerCase()))].sort(),
    [logs]
  );

  const availableSources = useMemo(
    () =>
      [...new Set(logs.map((log) => log.source_file))].sort(),
    [logs]
  );

  const selectedIncidentData = incidents.find(
    (incident) => incident.id === selectedIncident
  );

  const hasActiveFilters =
    search.trim() !== "" ||
    levelFilter !== "all" ||
    sourceFilter !== "all";

  function clearFilters() {
    setSearch("");
    setLevelFilter("all");
    setSourceFilter("all");
    setExpandedLogId(null);
  }

  async function handleUpload(file?: File) {
    if (!file || !selectedIncident) return;

    const extension = file.name.split(".").pop()?.toLowerCase();

    if (!["log", "txt"].includes(extension || "")) {
      setUploadMessage("Only .log and .txt files are supported.");
      return;
    }

    if (file.size > 5 * 1024 * 1024) {
      setUploadMessage("File size must not exceed 5 MB.");
      return;
    }

    try {
      setUploading(true);
      setUploadMessage("");

      const result = await logsService.upload(selectedIncident, file);

      setUploadMessage(
        `${result.entries_created} log entries imported from ${result.filename}.`
      );

      await loadLogs(selectedIncident);
    } catch (err) {
      setUploadMessage(getErrorMessage(err));
    } finally {
      setUploading(false);

      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    }
  }

  const summaryCards = [
    {
      label: "Total log entries",
      value: summary?.total_entries ?? 0,
      icon: FileText,
      color: "text-blue-400",
      background: "bg-blue-500/10",
    },
    {
      label: "Errors",
      value:
        (summary?.level_counts.error ?? 0) +
        (summary?.level_counts.critical ?? 0) +
        (summary?.level_counts.fatal ?? 0),
      icon: AlertCircle,
      color: "text-red-400",
      background: "bg-red-500/10",
    },
    {
      label: "Warnings",
      value:
        (summary?.level_counts.warning ?? 0) +
        (summary?.level_counts.warn ?? 0),
      icon: AlertTriangle,
      color: "text-amber-400",
      background: "bg-amber-500/10",
    },
    {
      label: "Info entries",
      value: summary?.level_counts.info ?? 0,
      icon: CheckCircle2,
      color: "text-emerald-400",
      background: "bg-emerald-500/10",
    },
  ];

  return (
    <div className="mx-auto w-full max-w-[1600px] space-y-7 p-5 md:p-8">
      <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
        <div>
          <div className="mb-2 flex items-center gap-2 text-xs text-zinc-500">
            <Activity size={14} />
            Workspace
            <span>/</span>
            <span className="text-zinc-300">Log Explorer</span>
          </div>

          <h1 className="text-2xl font-semibold tracking-tight text-white">
            Log Explorer
          </h1>

          <p className="mt-1 text-sm text-zinc-500">
            Inspect, search and analyze logs associated with your incidents.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={() =>
              selectedIncident && void loadLogs(selectedIncident)
            }
            disabled={!selectedIncident || logsLoading}
            className="flex h-10 items-center gap-2 rounded-lg border border-white/10 bg-white/[0.03] px-3 text-sm text-zinc-300 transition hover:bg-white/[0.07] disabled:opacity-40"
          >
            <RefreshCw
              size={14}
              className={logsLoading ? "animate-spin" : ""}
            />
            Refresh
          </button>

          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={!selectedIncident || uploading}
            className="flex h-10 items-center gap-2 rounded-lg bg-blue-500 px-4 text-sm font-medium text-white transition hover:bg-blue-400 disabled:opacity-40"
          >
            <Upload size={15} />
            {uploading ? "Uploading..." : "Upload logs"}
          </button>

          <input
            ref={fileInputRef}
            type="file"
            accept=".log,.txt"
            className="hidden"
            onChange={(event) =>
              void handleUpload(event.target.files?.[0])
            }
          />
        </div>
      </div>

      {uploadMessage && (
        <div className="flex items-start justify-between gap-3 rounded-lg border border-blue-500/20 bg-blue-500/[0.06] px-4 py-3 text-sm text-blue-300">
          <span>{uploadMessage}</span>

          <button
            onClick={() => setUploadMessage("")}
            aria-label="Dismiss upload message"
            className="shrink-0 text-blue-300/70 transition hover:text-blue-200"
          >
            <X size={15} />
          </button>
        </div>
      )}

      <section className="rounded-xl border border-white/[0.07] bg-[#13141a] p-5">
        <div className="mb-2 flex items-center gap-2">
          <label className="text-xs font-medium text-zinc-400">
            Select incident
          </label>
        </div>

        <select
          value={selectedIncident}
          onChange={(event) => setSelectedIncident(event.target.value)}
          disabled={incidentsLoading || incidents.length === 0}
          className="h-11 w-full max-w-xl rounded-lg border border-white/10 bg-[#1a1b23] px-3 text-sm text-zinc-200 outline-none transition focus:border-blue-500/50"
        >
          <option value="">
            {incidentsLoading
              ? "Loading incidents..."
              : "Select an incident"}
          </option>

          {incidents.map((incident) => (
            <option key={incident.id} value={incident.id}>
              {incident.title}
            </option>
          ))}
        </select>

        {selectedIncidentData && (
          <p className="mt-2 text-xs text-zinc-500">
            Incident ID: {selectedIncidentData.id}
          </p>
        )}
      </section>

      {error && (
        <div className="flex items-start gap-3 rounded-xl border border-red-500/20 bg-red-500/[0.06] p-4">
          <AlertCircle
            size={18}
            className="mt-0.5 shrink-0 text-red-400"
          />

          <div className="min-w-0 flex-1">
            <p className="text-sm font-medium text-red-300">
              Unable to load logs
            </p>

            <p className="mt-1 break-words text-xs text-red-400/80">
              {error}
            </p>

            <button
              onClick={() =>
                selectedIncident && void loadLogs(selectedIncident)
              }
              className="mt-3 text-xs font-medium text-red-300 underline"
            >
              Try again
            </button>
          </div>
        </div>
      )}

      {!incidentsLoading && incidents.length === 0 && !error && (
        <div className="rounded-xl border border-white/[0.07] bg-[#13141a] px-6 py-16 text-center">
          <AlertTriangle
            size={28}
            className="mx-auto mb-3 text-zinc-500"
          />

          <h3 className="text-sm font-medium text-zinc-200">
            No incidents available
          </h3>

          <p className="mt-1 text-xs text-zinc-500">
            Create an incident before uploading or exploring its logs.
          </p>
        </div>
      )}

      {selectedIncident && (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {summaryCards.map((item) => {
              const Icon = item.icon;

              return (
                <div
                  key={item.label}
                  className="rounded-xl border border-white/[0.07] bg-[#13141a] p-5"
                >
                  <div className="flex items-center justify-between">
                    <p className="text-xs text-zinc-500">
                      {item.label}
                    </p>

                    <div className={`rounded-lg p-2 ${item.background}`}>
                      <Icon size={16} className={item.color} />
                    </div>
                  </div>

                  <p className="mt-3 text-2xl font-semibold text-white">
                    {logsLoading
                      ? "—"
                      : item.value.toLocaleString()}
                  </p>
                </div>
              );
            })}
          </div>

          <section className="overflow-hidden rounded-xl border border-white/[0.07] bg-[#13141a]">
            <div className="flex flex-col justify-between gap-4 border-b border-white/[0.07] p-5">
              <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
                <div>
                  <h2 className="text-sm font-semibold text-zinc-100">
                    Log entries
                  </h2>

                  <p className="mt-1 text-xs text-zinc-500">
                    Showing {filteredLogs.length} of {logs.length} entries
                  </p>
                </div>

                {hasActiveFilters && (
                  <button
                    onClick={clearFilters}
                    className="flex items-center gap-1.5 self-start text-xs text-zinc-400 transition hover:text-white sm:self-auto"
                  >
                    <X size={13} />
                    Clear filters
                  </button>
                )}
              </div>

              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-[minmax(220px,1fr)_160px_minmax(160px,200px)]">
                <div className="relative">
                  <Search
                    size={15}
                    className="absolute left-3 top-1/2 -translate-y-1/2 text-zinc-500"
                  />

                  <input
                    value={search}
                    onChange={(event) => setSearch(event.target.value)}
                    placeholder="Search messages or source files..."
                    className="h-9 w-full rounded-lg border border-white/10 bg-white/[0.025] pl-9 pr-3 text-xs text-zinc-200 outline-none placeholder:text-zinc-600 focus:border-blue-500/50"
                  />
                </div>

                <div className="relative">
                  <Filter
                    size={14}
                    className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-zinc-500"
                  />

                  <select
                    value={levelFilter}
                    onChange={(event) =>
                      setLevelFilter(event.target.value)
                    }
                    className="h-9 w-full appearance-none rounded-lg border border-white/10 bg-[#1a1b23] pl-9 pr-8 text-xs text-zinc-300 outline-none focus:border-blue-500/50"
                  >
                    <option value="all">All levels</option>

                    {availableLevels.map((level) => (
                      <option key={level} value={level}>
                        {level.toUpperCase()}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="relative">
                  <FileText
                    size={14}
                    className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-zinc-500"
                  />

                  <select
                    value={sourceFilter}
                    onChange={(event) =>
                      setSourceFilter(event.target.value)
                    }
                    className="h-9 w-full appearance-none rounded-lg border border-white/10 bg-[#1a1b23] pl-9 pr-8 text-xs text-zinc-300 outline-none focus:border-blue-500/50"
                  >
                    <option value="all">All source files</option>

                    {availableSources.map((source) => (
                      <option key={source} value={source}>
                        {source}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            </div>

            {logsLoading ? (
              <div className="space-y-3 p-5">
                {[1, 2, 3, 4, 5].map((item) => (
                  <div
                    key={item}
                    className="h-16 animate-pulse rounded-lg bg-white/[0.035]"
                  />
                ))}
              </div>
            ) : filteredLogs.length === 0 ? (
              <div className="px-6 py-16 text-center">
                <FileText
                  size={28}
                  className="mx-auto mb-3 text-zinc-600"
                />

                <h3 className="text-sm font-medium text-zinc-300">
                  {logs.length === 0
                    ? "No logs available"
                    : "No matching log entries"}
                </h3>

                <p className="mt-1 text-xs text-zinc-500">
                  {logs.length === 0
                    ? "Upload a .log or .txt file to populate this incident's logs."
                    : "Try changing your search or filters."}
                </p>

                {hasActiveFilters && logs.length > 0 && (
                  <button
                    onClick={clearFilters}
                    className="mt-4 text-xs font-medium text-blue-400 transition hover:text-blue-300"
                  >
                    Clear all filters
                  </button>
                )}
              </div>
            ) : (
              <div className="divide-y divide-white/[0.05]">
                {filteredLogs.map((log) => {
                  const level = log.level.toLowerCase();
                  const expanded = expandedLogId === log.id;

                  return (
                    <div
                      key={log.id}
                      className="transition hover:bg-white/[0.02]"
                    >
                      <button
                        type="button"
                        onClick={() =>
                          setExpandedLogId(
                            expanded ? null : log.id
                          )
                        }
                        aria-expanded={expanded}
                        className="grid w-full gap-3 px-5 py-4 text-left lg:grid-cols-[160px_85px_minmax(0,1fr)_24px]"
                      >
                        <div className="flex items-center gap-2 text-xs text-zinc-500">
                          <Clock3
                            size={13}
                            className="shrink-0"
                          />

                          <span>{formatDate(log.timestamp ?? log.created_at)}</span>
                        </div>

                        <div>
                          <span
                            className={`inline-flex rounded-md border px-2 py-1 text-[10px] font-semibold uppercase tracking-wide ${
                              severityStyles[level] ||
                              "border-white/10 bg-white/[0.04] text-zinc-400"
                            }`}
                          >
                            {log.level}
                          </span>
                        </div>

                        <div className="min-w-0">
                          <p className="break-words font-mono text-xs leading-6 text-zinc-300">
                            {log.message}
                          </p>

                          <p className="mt-1 truncate text-[10px] text-zinc-600">
                            {log.source_file} · Line {log.line_number}
                          </p>
                        </div>

                        <div className="flex items-center justify-end text-zinc-500">
                          {expanded ? (
                            <ChevronUp size={16} />
                          ) : (
                            <ChevronDown size={16} />
                          )}
                        </div>
                      </button>

                      {expanded && (
                        <div className="border-t border-white/[0.05] bg-white/[0.015] px-5 py-4">
                          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                            <div>
                              <p className="text-[10px] font-medium uppercase tracking-wider text-zinc-600">
                                Source file
                              </p>

                              <p className="mt-1 break-all text-xs text-zinc-300">
                                {log.source_file || "Not available"}
                              </p>
                            </div>

                            <div>
                              <p className="text-[10px] font-medium uppercase tracking-wider text-zinc-600">
                                Line number
                              </p>

                              <p className="mt-1 text-xs text-zinc-300">
                                {log.line_number ?? "Not available"}
                              </p>
                            </div>

                            <div>
                              <p className="text-[10px] font-medium uppercase tracking-wider text-zinc-600">
                                Timestamp
                              </p>

                              <p className="mt-1 text-xs text-zinc-300">
                                {formatDate(log.timestamp ?? log.created_at)}
                              </p>
                            </div>

                            <div>
                              <p className="text-[10px] font-medium uppercase tracking-wider text-zinc-600">
                                Log level
                              </p>

                              <p className="mt-1 text-xs uppercase text-zinc-300">
                                {log.level}
                              </p>
                            </div>

                            <div>
                              <p className="text-[10px] font-medium uppercase tracking-wider text-zinc-600">
                                Log entry ID
                              </p>

                              <p className="mt-1 break-all font-mono text-xs text-zinc-300">
                                {log.id}
                              </p>
                            </div>
                          </div>

                          <div className="mt-4">
                            <p className="mb-2 text-[10px] font-medium uppercase tracking-wider text-zinc-600">
                              Full message
                            </p>

                            <pre className="overflow-x-auto whitespace-pre-wrap break-words rounded-lg border border-white/[0.06] bg-[#0e0f14] p-3 font-mono text-xs leading-6 text-zinc-300">
                              {log.message}
                            </pre>
                          </div>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </section>

          {summary && (
            <div className="flex flex-wrap items-center gap-x-6 gap-y-2 text-xs text-zinc-500">
              <span>
                <span className="text-zinc-400">First entry:</span>{" "}
                {formatDate(summary.first_timestamp)}
              </span>

              <span>
                <span className="text-zinc-400">Latest entry:</span>{" "}
                {formatDate(summary.last_timestamp)}
              </span>
            </div>
          )}
        </>
      )}
    </div>
  );
}