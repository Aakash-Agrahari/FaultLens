import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertCircle,
  AlertTriangle,
  BrainCircuit,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  Clock3,
  Cpu,
  FileSearch,
  Info,
  Lightbulb,
  LoaderCircle,
  RefreshCw,
  Search,
  ShieldAlert,
  Sparkles,
  Target,
  XCircle,
} from "lucide-react";
import { incidentsService } from "@/services/incidents.service";
import { investigationsService } from "@/services/investigations.service";
import type {
  AIInvestigationHistoryItem,
  Incident,
  IncidentInvestigationResponse,
} from "@/types/api";

function formatDate(value: string | null) {
  if (!value) return "Not available";

  return new Date(value).toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function formatConfidence(value: number) {
  return `${Math.round(value * 100)}%`;
}

function getStatusStyles(status: string) {
  switch (status.toLowerCase()) {
    case "completed":
      return "border-emerald-500/20 bg-emerald-500/10 text-emerald-400";
    case "pending":
      return "border-amber-500/20 bg-amber-500/10 text-amber-400";
    case "failed":
      return "border-red-500/20 bg-red-500/10 text-red-400";
    default:
      return "border-zinc-700 bg-zinc-800/60 text-zinc-400";
  }
}

function StatusIcon({ status }: { status: string }) {
  switch (status.toLowerCase()) {
    case "completed":
      return <CheckCircle2 size={14} />;
    case "pending":
      return <Clock3 size={14} />;
    case "failed":
      return <XCircle size={14} />;
    default:
      return <Info size={14} />;
  }
}

function SectionHeading({
  icon: Icon,
  title,
  description,
}: {
  icon: typeof BrainCircuit;
  title: string;
  description?: string;
}) {
  return (
    <div className="mb-4 flex items-start gap-3">
      <div className="rounded-lg border border-zinc-800 bg-zinc-900 p-2 text-zinc-400">
        <Icon size={17} />
      </div>

      <div>
        <h3 className="text-sm font-semibold text-zinc-100">{title}</h3>
        {description && (
          <p className="mt-1 text-xs text-zinc-500">{description}</p>
        )}
      </div>
    </div>
  );
}

function EmptySection({
  message,
}: {
  message: string;
}) {
  return (
    <div className="rounded-lg border border-dashed border-zinc-800 px-4 py-8 text-center text-sm text-zinc-500">
      {message}
    </div>
  );
}

export default function Investigations() {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [selectedIncidentId, setSelectedIncidentId] = useState("");
  const [history, setHistory] = useState<AIInvestigationHistoryItem[]>([]);
  const [selectedInvestigationId, setSelectedInvestigationId] = useState("");
  const [structuredResult, setStructuredResult] =
    useState<IncidentInvestigationResponse | null>(null);

  const [incidentsLoading, setIncidentsLoading] = useState(true);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [runningAI, setRunningAI] = useState(false);
  const [runningStructured, setRunningStructured] = useState(false);

  const [pageError, setPageError] = useState("");
  const [historyError, setHistoryError] = useState("");
  const [actionError, setActionError] = useState("");
  const [search, setSearch] = useState("");
  const [activeTab, setActiveTab] = useState<"ai" | "structured">("ai");

  const selectedIncident = useMemo(
    () => incidents.find((incident) => incident.id === selectedIncidentId),
    [incidents, selectedIncidentId],
  );

  const selectedInvestigation = useMemo(
    () =>
      history.find(
        (item) => item.investigation_id === selectedInvestigationId,
      ) ?? history[0],
    [history, selectedInvestigationId],
  );

  const loadIncidents = useCallback(async () => {
    setIncidentsLoading(true);
    setPageError("");

    try {
      const result = await incidentsService.getAll();
      setIncidents(result);

      setSelectedIncidentId((current) => {
        if (current && result.some((item) => item.id === current)) {
          return current;
        }

        return result[0]?.id ?? "";
      });
    } catch {
      setPageError("Unable to load incidents. Please try again.");
    } finally {
      setIncidentsLoading(false);
    }
  }, []);

  const loadHistory = useCallback(async (incidentId: string) => {
    if (!incidentId) {
      setHistory([]);
      setSelectedInvestigationId("");
      return;
    }

    setHistoryLoading(true);
    setHistoryError("");

    try {
      const result = await investigationsService.getHistory(incidentId);
      setHistory(result.investigations);

      setSelectedInvestigationId((current) => {
        if (
          current &&
          result.investigations.some(
            (item) => item.investigation_id === current,
          )
        ) {
          return current;
        }

        return result.investigations[0]?.investigation_id ?? "";
      });
    } catch {
      setHistory([]);
      setSelectedInvestigationId("");
      setHistoryError("Unable to load investigation history.");
    } finally {
      setHistoryLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadIncidents();
  }, [loadIncidents]);

  useEffect(() => {
    setHistory([]);
    setSelectedInvestigationId("");
    setStructuredResult(null);
    setActionError("");

    if (selectedIncidentId) {
      void loadHistory(selectedIncidentId);
    }
  }, [selectedIncidentId, loadHistory]);

  const handleRunAI = async () => {
    if (!selectedIncidentId || runningAI) return;

    setRunningAI(true);
    setActionError("");

    try {
      const result = await investigationsService.runAI(selectedIncidentId);

      await loadHistory(selectedIncidentId);

      setSelectedInvestigationId(result.investigation_id);
      setActiveTab("ai");
    } catch (error: unknown) {
      const message =
        typeof error === "object" &&
        error !== null &&
        "response" in error
          ? (
              error as {
                response?: {
                  data?: { detail?: string };
                };
              }
            ).response?.data?.detail
          : undefined;

      setActionError(
        message || "AI investigation failed. Please try again.",
      );

      await loadHistory(selectedIncidentId);
    } finally {
      setRunningAI(false);
    }
  };

  const handleRunStructured = async () => {
    if (!selectedIncidentId || runningStructured) return;

    setRunningStructured(true);
    setActionError("");

    try {
      const result =
        await investigationsService.runStructured(selectedIncidentId);

      setStructuredResult(result);
      setActiveTab("structured");
    } catch (error: unknown) {
      const message =
        typeof error === "object" &&
        error !== null &&
        "response" in error
          ? (
              error as {
                response?: {
                  data?: { detail?: string };
                };
              }
            ).response?.data?.detail
          : undefined;

      setActionError(
        message || "Structured investigation failed. Please try again.",
      );
    } finally {
      setRunningStructured(false);
    }
  };

  const filteredHistory = history.filter((item) => {
    const query = search.toLowerCase();

    return (
      item.investigation_id.toLowerCase().includes(query) ||
      item.status.toLowerCase().includes(query) ||
      (item.provider ?? "").toLowerCase().includes(query) ||
      (item.model ?? "").toLowerCase().includes(query)
    );
  });

  const analysis = selectedInvestigation?.analysis;

  const usageEntries = analysis
    ? Object.entries(selectedInvestigation?.usage ?? {})
    : [];

  return (
    <div className="mx-auto w-full max-w-[1600px] space-y-6 p-5 md:p-7">
      <div className="flex flex-col justify-between gap-4 xl:flex-row xl:items-center">
        <div>
          <div className="mb-2 flex items-center gap-2 text-xs text-zinc-500">
            <span>FaultLens</span>
            <ChevronRight size={13} />
            <span>Investigations</span>
          </div>

          <h1 className="text-2xl font-semibold tracking-tight text-zinc-100">
            AI Investigations
          </h1>

          <p className="mt-1 text-sm text-zinc-500">
            Investigate incidents, examine evidence and understand probable root causes.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => void loadHistory(selectedIncidentId)}
            disabled={!selectedIncidentId || historyLoading}
            className="inline-flex items-center gap-2 rounded-lg border border-zinc-800 bg-zinc-900 px-3 py-2 text-sm text-zinc-300 transition hover:bg-zinc-800 disabled:opacity-50"
          >
            <RefreshCw
              size={15}
              className={historyLoading ? "animate-spin" : ""}
            />
            Refresh history
          </button>

          <button
            onClick={handleRunAI}
            disabled={!selectedIncidentId || runningAI || incidentsLoading}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-500 px-4 py-2 text-sm font-medium text-white transition hover:bg-indigo-400 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {runningAI ? (
              <LoaderCircle size={16} className="animate-spin" />
            ) : (
              <Sparkles size={16} />
            )}

            {runningAI ? "Investigating..." : "Run AI investigation"}
          </button>
        </div>
      </div>

      {pageError && (
        <div className="flex items-center justify-between rounded-lg border border-red-500/20 bg-red-500/5 p-4 text-sm text-red-400">
          <div className="flex items-center gap-2">
            <AlertCircle size={17} />
            {pageError}
          </div>

          <button
            onClick={() => void loadIncidents()}
            className="text-xs font-medium underline"
          >
            Retry
          </button>
        </div>
      )}

      {actionError && (
        <div className="flex items-start justify-between gap-3 rounded-lg border border-red-500/20 bg-red-500/5 p-4 text-sm text-red-400">
          <div className="flex items-center gap-2">
            <AlertCircle size={17} />
            {actionError}
          </div>

          <button
            onClick={() => setActionError("")}
            aria-label="Dismiss error"
          >
            <XCircle size={16} />
          </button>
        </div>
      )}

      <section className="rounded-xl border border-zinc-800 bg-[#111218] p-4 md:p-5">
        <div className="mb-3 flex items-center gap-2 text-sm font-medium text-zinc-300">
          <ShieldAlert size={16} className="text-indigo-400" />
          Select an incident
        </div>

        {incidentsLoading ? (
          <div className="h-10 animate-pulse rounded-lg bg-zinc-800/60" />
        ) : incidents.length === 0 ? (
          <p className="text-sm text-zinc-500">
            No incidents available. Create an incident before starting an investigation.
          </p>
        ) : (
          <select
            value={selectedIncidentId}
            onChange={(event) => setSelectedIncidentId(event.target.value)}
            className="w-full max-w-2xl rounded-lg border border-zinc-800 bg-[#0c0d11] px-3 py-3 text-sm text-zinc-200 outline-none transition focus:border-indigo-500"
          >
            {incidents.map((incident) => (
              <option key={incident.id} value={incident.id}>
                {incident.title} · {incident.severity.toUpperCase()} ·{" "}
                {incident.status}
              </option>
            ))}
          </select>
        )}

        {selectedIncident && (
          <div className="mt-3 flex flex-wrap items-center gap-3 text-xs text-zinc-500">
            <span>
              Incident ID:{" "}
              <span className="font-mono text-zinc-400">
                {selectedIncident.id}
              </span>
            </span>

            <span className="text-zinc-700">•</span>

            <span>
              Created {formatDate(selectedIncident.created_at)}
            </span>
          </div>
        )}
      </section>

      {selectedIncident && (
        <>
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
            <div className="rounded-xl border border-zinc-800 bg-[#111218] p-4">
              <div className="flex items-center justify-between">
                <span className="text-xs text-zinc-500">
                  Total investigations
                </span>
                <BrainCircuit size={17} className="text-indigo-400" />
              </div>
              <p className="mt-3 text-2xl font-semibold text-zinc-100">
                {history.length}
              </p>
              <p className="mt-1 text-xs text-zinc-500">
                Recorded AI runs
              </p>
            </div>

            <div className="rounded-xl border border-zinc-800 bg-[#111218] p-4">
              <div className="flex items-center justify-between">
                <span className="text-xs text-zinc-500">Completed</span>
                <CheckCircle2 size={17} className="text-emerald-400" />
              </div>
              <p className="mt-3 text-2xl font-semibold text-zinc-100">
                {history.filter((item) => item.status === "completed").length}
              </p>
              <p className="mt-1 text-xs text-zinc-500">
                Successful AI runs
              </p>
            </div>

            <div className="rounded-xl border border-zinc-800 bg-[#111218] p-4">
              <div className="flex items-center justify-between">
                <span className="text-xs text-zinc-500">Failed</span>
                <AlertTriangle size={17} className="text-red-400" />
              </div>
              <p className="mt-3 text-2xl font-semibold text-zinc-100">
                {history.filter((item) => item.status === "failed").length}
              </p>
              <p className="mt-1 text-xs text-zinc-500">
                Unsuccessful AI runs
              </p>
            </div>

            <div className="rounded-xl border border-zinc-800 bg-[#111218] p-4">
              <div className="flex items-center justify-between">
                <span className="text-xs text-zinc-500">Latest run</span>
                <Clock3 size={17} className="text-amber-400" />
              </div>
              <p className="mt-3 text-sm font-semibold text-zinc-100">
                {history[0] ? formatDate(history[0].created_at) : "No runs yet"}
              </p>
              <p className="mt-1 text-xs text-zinc-500">
                Most recent investigation
              </p>
            </div>
          </div>

          <div className="grid gap-5 xl:grid-cols-[340px_minmax(0,1fr)]">
            <aside className="min-w-0 rounded-xl border border-zinc-800 bg-[#111218]">
              <div className="border-b border-zinc-800 p-4">
                <div className="flex items-center justify-between">
                  <h2 className="text-sm font-semibold text-zinc-100">
                    Investigation history
                  </h2>
                  <span className="rounded-md bg-zinc-800 px-2 py-1 text-xs text-zinc-400">
                    {history.length}
                  </span>
                </div>

                <div className="relative mt-4">
                  <Search
                    size={15}
                    className="absolute left-3 top-1/2 -translate-y-1/2 text-zinc-500"
                  />
                  <input
                    value={search}
                    onChange={(event) => setSearch(event.target.value)}
                    placeholder="Search investigations..."
                    className="w-full rounded-lg border border-zinc-800 bg-[#0c0d11] py-2 pl-9 pr-3 text-xs text-zinc-200 outline-none focus:border-indigo-500"
                  />
                </div>
              </div>

              <div className="max-h-[620px] space-y-1 overflow-y-auto p-2">
                {historyLoading ? (
                  <div className="space-y-2 p-2">
                    {[1, 2, 3].map((item) => (
                      <div
                        key={item}
                        className="h-20 animate-pulse rounded-lg bg-zinc-800/50"
                      />
                    ))}
                  </div>
                ) : historyError ? (
                  <div className="p-4 text-center text-xs text-red-400">
                    {historyError}
                    <button
                      onClick={() => void loadHistory(selectedIncidentId)}
                      className="mt-2 block w-full underline"
                    >
                      Retry
                    </button>
                  </div>
                ) : filteredHistory.length === 0 ? (
                  <EmptySection
                    message={
                      history.length === 0
                        ? "No AI investigations have been run for this incident."
                        : "No investigations match your search."
                    }
                  />
                ) : (
                  filteredHistory.map((item) => {
                    const isSelected =
                      selectedInvestigation?.investigation_id ===
                      item.investigation_id;

                    return (
                      <button
                        key={item.investigation_id}
                        onClick={() =>
                          setSelectedInvestigationId(item.investigation_id)
                        }
                        className={`w-full rounded-lg border p-3 text-left transition ${
                          isSelected
                            ? "border-indigo-500/40 bg-indigo-500/10"
                            : "border-transparent hover:border-zinc-800 hover:bg-zinc-900"
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-mono text-[11px] text-zinc-400">
                            {item.investigation_id.slice(0, 13)}...
                          </span>

                          <span
                            className={`inline-flex items-center gap-1 rounded-md border px-2 py-1 text-[10px] ${getStatusStyles(item.status)}`}
                          >
                            <StatusIcon status={item.status} />
                            {item.status}
                          </span>
                        </div>

                        <p className="mt-3 text-xs text-zinc-400">
                          {formatDate(item.created_at)}
                        </p>

                        <p className="mt-1 truncate text-xs text-zinc-500">
                          {item.model || "Model information unavailable"}
                        </p>
                      </button>
                    );
                  })
                )}
              </div>
            </aside>

            <section className="min-w-0 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-zinc-800">
                <div className="flex gap-5">
                  <button
                    onClick={() => setActiveTab("ai")}
                    className={`border-b-2 pb-3 text-sm font-medium transition ${
                      activeTab === "ai"
                        ? "border-indigo-400 text-indigo-400"
                        : "border-transparent text-zinc-500 hover:text-zinc-300"
                    }`}
                  >
                    AI analysis
                  </button>

                  <button
                    onClick={() => setActiveTab("structured")}
                    className={`border-b-2 pb-3 text-sm font-medium transition ${
                      activeTab === "structured"
                        ? "border-indigo-400 text-indigo-400"
                        : "border-transparent text-zinc-500 hover:text-zinc-300"
                    }`}
                  >
                    Structured analysis
                  </button>
                </div>

                {activeTab === "structured" && (
                  <button
                    onClick={handleRunStructured}
                    disabled={runningStructured}
                    className="mb-2 inline-flex items-center gap-2 rounded-lg border border-zinc-800 bg-zinc-900 px-3 py-2 text-xs text-zinc-300 hover:bg-zinc-800 disabled:opacity-50"
                  >
                    {runningStructured ? (
                      <LoaderCircle size={14} className="animate-spin" />
                    ) : (
                      <Activity size={14} />
                    )}
                    Run structured analysis
                  </button>
                )}
              </div>

              {activeTab === "ai" && (
                <>
                  {!selectedInvestigation ? (
                    <div className="flex min-h-[350px] flex-col items-center justify-center rounded-xl border border-dashed border-zinc-800 bg-[#111218] p-8 text-center">
                      <div className="mb-4 rounded-2xl border border-indigo-500/20 bg-indigo-500/10 p-4 text-indigo-400">
                        <BrainCircuit size={28} />
                      </div>
                      <h3 className="text-base font-semibold text-zinc-200">
                        No AI investigation available
                      </h3>
                      <p className="mt-2 max-w-md text-sm text-zinc-500">
                        Run an AI investigation to analyze the available incident evidence and generate a root-cause report.
                      </p>
                      <button
                        onClick={handleRunAI}
                        disabled={runningAI}
                        className="mt-5 inline-flex items-center gap-2 rounded-lg bg-indigo-500 px-4 py-2.5 text-sm font-medium text-white hover:bg-indigo-400 disabled:opacity-50"
                      >
                        <Sparkles size={16} />
                        Start investigation
                      </button>
                    </div>
                  ) : selectedInvestigation.status === "failed" ? (
                    <div className="rounded-xl border border-red-500/20 bg-red-500/5 p-6">
                      <div className="flex items-center gap-2 text-red-400">
                        <XCircle size={19} />
                        <h3 className="font-semibold">
                          Investigation failed
                        </h3>
                      </div>
                      <p className="mt-3 text-sm text-zinc-400">
                        {selectedInvestigation.error_message ||
                          "The investigation could not be completed."}
                      </p>
                      <button
                        onClick={handleRunAI}
                        disabled={runningAI}
                        className="mt-5 rounded-lg border border-zinc-700 px-4 py-2 text-sm text-zinc-300 hover:bg-zinc-900 disabled:opacity-50"
                      >
                        Retry investigation
                      </button>
                    </div>
                  ) : selectedInvestigation.status === "pending" ? (
                    <div className="rounded-xl border border-amber-500/20 bg-amber-500/5 p-6">
                      <div className="flex items-center gap-2 text-amber-400">
                        <Clock3 size={19} />
                        <h3 className="font-semibold">
                          Investigation pending
                        </h3>
                      </div>
                      <p className="mt-2 text-sm text-zinc-400">
                        This investigation has not yet completed.
                      </p>
                    </div>
                  ) : analysis ? (
                    <>
                      <div className="rounded-xl border border-indigo-500/20 bg-indigo-500/[0.06] p-5">
                        <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
                          <div className="flex items-center gap-2 text-xs font-medium uppercase tracking-wide text-indigo-400">
                            <Target size={15} />
                            Likely root cause
                          </div>

                          <span className="rounded-md border border-indigo-500/20 bg-indigo-500/10 px-2 py-1 text-xs text-indigo-300">
                            {formatConfidence(analysis.confidence)} confidence
                          </span>
                        </div>

                        <h2 className="text-lg font-semibold leading-relaxed text-zinc-100">
                          {analysis.likely_root_cause}
                        </h2>

                        <div className="mt-4 h-1.5 overflow-hidden rounded-full bg-zinc-800">
                          <div
                            className="h-full rounded-full bg-indigo-400"
                            style={{
                              width: `${Math.min(100, Math.max(0, analysis.confidence * 100))}%`,
                            }}
                          />
                        </div>

                        <p className="mt-2 text-[11px] text-zinc-500">
                          Model-reported confidence. This is not a verified probability.
                        </p>
                      </div>

                      <div className="rounded-xl border border-zinc-800 bg-[#111218] p-5">
                        <SectionHeading
                          icon={FileSearch}
                          title="Investigation explanation"
                          description="The reasoning provided by the AI model."
                        />
                        <p className="whitespace-pre-wrap text-sm leading-7 text-zinc-400">
                          {analysis.explanation}
                        </p>
                      </div>

                      <div className="grid gap-4 lg:grid-cols-2">
                        <div className="rounded-xl border border-zinc-800 bg-[#111218] p-5">
                          <SectionHeading
                            icon={CheckCircle2}
                            title="Supporting evidence"
                            description="Evidence cited by the investigation."
                          />

                          {analysis.supporting_evidence.length === 0 ? (
                            <EmptySection message="No supporting evidence provided." />
                          ) : (
                            <ul className="space-y-3">
                              {analysis.supporting_evidence.map(
                                (evidence, index) => (
                                  <li
                                    key={index}
                                    className="flex gap-2 text-sm leading-6 text-zinc-400"
                                  >
                                    <CheckCircle2
                                      size={15}
                                      className="mt-1 shrink-0 text-emerald-400"
                                    />
                                    {evidence}
                                  </li>
                                ),
                              )}
                            </ul>
                          )}
                        </div>

                        <div className="rounded-xl border border-zinc-800 bg-[#111218] p-5">
                          <SectionHeading
                            icon={AlertTriangle}
                            title="Alternative causes"
                            description="Other plausible explanations."
                          />

                          {analysis.alternative_causes.length === 0 ? (
                            <EmptySection message="No alternative causes provided." />
                          ) : (
                            <ul className="space-y-3">
                              {analysis.alternative_causes.map(
                                (cause, index) => (
                                  <li
                                    key={index}
                                    className="flex gap-2 text-sm leading-6 text-zinc-400"
                                  >
                                    <AlertTriangle
                                      size={15}
                                      className="mt-1 shrink-0 text-amber-400"
                                    />
                                    {cause}
                                  </li>
                                ),
                              )}
                            </ul>
                          )}
                        </div>
                      </div>

                      <div className="rounded-xl border border-zinc-800 bg-[#111218] p-5">
                        <SectionHeading
                          icon={Lightbulb}
                          title="Recommended actions"
                          description="Suggested next steps. These actions are not automatically executed."
                        />

                        {analysis.recommended_actions.length === 0 ? (
                          <EmptySection message="No recommended actions provided." />
                        ) : (
                          <div className="space-y-3">
                            {analysis.recommended_actions.map(
                              (action, index) => (
                                <div
                                  key={index}
                                  className="flex gap-3 rounded-lg border border-zinc-800/80 bg-zinc-900/40 p-3"
                                >
                                  <span className="flex size-6 shrink-0 items-center justify-center rounded-md bg-indigo-500/10 text-xs font-semibold text-indigo-400">
                                    {index + 1}
                                  </span>
                                  <p className="text-sm leading-6 text-zinc-300">
                                    {action}
                                  </p>
                                </div>
                              ),
                            )}
                          </div>
                        )}
                      </div>

                      <div className="rounded-xl border border-zinc-800 bg-[#111218] p-5">
                        <SectionHeading
                          icon={Info}
                          title="Missing information"
                          description="Additional information that could improve the investigation."
                        />

                        {analysis.missing_information.length === 0 ? (
                          <EmptySection message="No additional information requested." />
                        ) : (
                          <ul className="space-y-3">
                            {analysis.missing_information.map(
                              (item, index) => (
                                <li
                                  key={index}
                                  className="flex gap-2 text-sm leading-6 text-zinc-400"
                                >
                                  <Info
                                    size={15}
                                    className="mt-1 shrink-0 text-blue-400"
                                  />
                                  {item}
                                </li>
                              ),
                            )}
                          </ul>
                        )}
                      </div>

                      <div className="rounded-xl border border-zinc-800 bg-[#111218] p-5">
                        <SectionHeading
                          icon={Cpu}
                          title="Generation details"
                          description="Information returned by the AI provider."
                        />

                        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                          <div>
                            <p className="text-xs text-zinc-500">Provider</p>
                            <p className="mt-1 text-sm text-zinc-200">
                              {selectedInvestigation.provider || "Unavailable"}
                            </p>
                          </div>

                          <div>
                            <p className="text-xs text-zinc-500">Model</p>
                            <p className="mt-1 break-all text-sm text-zinc-200">
                              {selectedInvestigation.model || "Unavailable"}
                            </p>
                          </div>

                          <div>
                            <p className="text-xs text-zinc-500">Created</p>
                            <p className="mt-1 text-sm text-zinc-200">
                              {formatDate(selectedInvestigation.created_at)}
                            </p>
                          </div>

                          <div>
                            <p className="text-xs text-zinc-500">Completed</p>
                            <p className="mt-1 text-sm text-zinc-200">
                              {formatDate(selectedInvestigation.completed_at)}
                            </p>
                          </div>
                        </div>

                        {usageEntries.length > 0 && (
                          <div className="mt-5 border-t border-zinc-800 pt-4">
                            <p className="mb-3 text-xs font-medium text-zinc-400">
                              Usage metadata
                            </p>

                            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                              {usageEntries.map(([key, value]) => (
                                <div key={key}>
                                  <p className="text-xs capitalize text-zinc-500">
                                    {key.replaceAll("_", " ")}
                                  </p>
                                  <p className="mt-1 break-all text-sm text-zinc-200">
                                    {typeof value === "object"
                                      ? JSON.stringify(value)
                                      : String(value)}
                                  </p>
                                </div>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    </>
                  ) : (
                    <EmptySection message="No analysis data is available for this investigation." />
                  )}
                </>
              )}

              {activeTab === "structured" && (
                <>
                  {!structuredResult ? (
                    <div className="flex min-h-[350px] flex-col items-center justify-center rounded-xl border border-dashed border-zinc-800 bg-[#111218] p-8 text-center">
                      <div className="mb-4 rounded-2xl border border-indigo-500/20 bg-indigo-500/10 p-4 text-indigo-400">
                        <Activity size={28} />
                      </div>

                      <h3 className="text-base font-semibold text-zinc-200">
                        Structured log analysis
                      </h3>

                      <p className="mt-2 max-w-md text-sm text-zinc-500">
                        Run the structured investigation to inspect log patterns, event correlations and anomalies.
                      </p>

                      <button
                        onClick={handleRunStructured}
                        disabled={runningStructured}
                        className="mt-5 inline-flex items-center gap-2 rounded-lg bg-indigo-500 px-4 py-2.5 text-sm font-medium text-white hover:bg-indigo-400 disabled:opacity-50"
                      >
                        {runningStructured ? (
                          <LoaderCircle size={16} className="animate-spin" />
                        ) : (
                          <Activity size={16} />
                        )}
                        Run structured analysis
                      </button>
                    </div>
                  ) : (
                    <>
                      <div className="grid gap-3 sm:grid-cols-3">
                        <div className="rounded-xl border border-zinc-800 bg-[#111218] p-4">
                          <p className="text-xs text-zinc-500">
                            Total log entries
                          </p>
                          <p className="mt-2 text-2xl font-semibold text-zinc-100">
                            {structuredResult.summary.total_entries}
                          </p>
                        </div>

                        <div className="rounded-xl border border-zinc-800 bg-[#111218] p-4">
                          <p className="text-xs text-zinc-500">
                            Pattern findings
                          </p>
                          <p className="mt-2 text-2xl font-semibold text-zinc-100">
                            {structuredResult.pattern_analysis.findings.length}
                          </p>
                        </div>

                        <div className="rounded-xl border border-zinc-800 bg-[#111218] p-4">
                          <p className="text-xs text-zinc-500">
                            Anomalies detected
                          </p>
                          <p className="mt-2 text-2xl font-semibold text-zinc-100">
                            {structuredResult.anomalies.anomalies.length}
                          </p>
                        </div>
                      </div>

                      <div className="rounded-xl border border-zinc-800 bg-[#111218] p-5">
                        <SectionHeading
                          icon={AlertTriangle}
                          title="Pattern findings"
                          description="Rule-based findings from available incident logs."
                        />

                        {structuredResult.pattern_analysis.findings.length ===
                        0 ? (
                          <EmptySection message="No pattern findings were returned." />
                        ) : (
                          <div className="space-y-3">
                            {structuredResult.pattern_analysis.findings.map(
                              (finding) => (
                                <div
                                  key={finding.rule_id}
                                  className="rounded-lg border border-zinc-800 p-4"
                                >
                                  <div className="flex flex-wrap items-center justify-between gap-2">
                                    <h4 className="text-sm font-medium text-zinc-200">
                                      {finding.title}
                                    </h4>
                                    <span className="rounded-md bg-zinc-800 px-2 py-1 text-xs text-zinc-400">
                                      {finding.severity}
                                    </span>
                                  </div>

                                  <p className="mt-2 text-sm leading-6 text-zinc-400">
                                    {finding.description}
                                  </p>

                                  <p className="mt-3 text-xs text-zinc-500">
                                    {finding.occurrences} occurrences ·{" "}
                                    {finding.evidence.length} evidence entries
                                  </p>
                                </div>
                              ),
                            )}
                          </div>
                        )}
                      </div>

                      <div className="rounded-xl border border-zinc-800 bg-[#111218] p-5">
                        <SectionHeading
                          icon={Activity}
                          title="Correlated events"
                          description="Groups of related log events."
                        />

                        {structuredResult.correlations.groups.length === 0 ? (
                          <EmptySection message="No correlation groups were returned." />
                        ) : (
                          <div className="space-y-3">
                            {structuredResult.correlations.groups.map(
                              (group, index) => (
                                <div
                                  key={`${group.start_timestamp}-${index}`}
                                  className="rounded-lg border border-zinc-800 p-4"
                                >
                                  <div className="flex flex-wrap justify-between gap-2">
                                    <span className="text-sm font-medium text-zinc-200">
                                      Correlation group {index + 1}
                                    </span>
                                    <span className="text-xs text-zinc-500">
                                      {group.event_count} events
                                    </span>
                                  </div>

                                  <p className="mt-2 text-xs text-zinc-500">
                                    {formatDate(group.start_timestamp)} –{" "}
                                    {formatDate(group.end_timestamp)}
                                  </p>
                                </div>
                              ),
                            )}
                          </div>
                        )}
                      </div>

                      <div className="rounded-xl border border-zinc-800 bg-[#111218] p-5">
                        <SectionHeading
                          icon={AlertCircle}
                          title="Anomalies"
                          description="Unusual log activity identified by the analysis."
                        />

                        {structuredResult.anomalies.anomalies.length === 0 ? (
                          <EmptySection message="No anomalies were returned." />
                        ) : (
                          <div className="space-y-3">
                            {structuredResult.anomalies.anomalies.map(
                              (anomaly, index) => (
                                <div
                                  key={`${anomaly.bucket_start}-${index}`}
                                  className="rounded-lg border border-zinc-800 p-4"
                                >
                                  <div className="flex flex-wrap items-center justify-between gap-2">
                                    <span className="text-sm font-medium text-zinc-200">
                                      Anomaly {index + 1}
                                    </span>
                                    <span className="text-xs text-amber-400">
                                      {anomaly.event_count} events
                                    </span>
                                  </div>

                                  <div className="mt-3 grid gap-3 sm:grid-cols-3">
                                    <div>
                                      <p className="text-xs text-zinc-500">
                                        Baseline
                                      </p>
                                      <p className="mt-1 text-sm text-zinc-300">
                                        {anomaly.baseline_count}
                                      </p>
                                    </div>

                                    <div>
                                      <p className="text-xs text-zinc-500">
                                        Threshold
                                      </p>
                                      <p className="mt-1 text-sm text-zinc-300">
                                        {anomaly.threshold}
                                      </p>
                                    </div>

                                    <div>
                                      <p className="text-xs text-zinc-500">
                                        Time bucket
                                      </p>
                                      <p className="mt-1 text-sm text-zinc-300">
                                        {formatDate(anomaly.bucket_start)}
                                      </p>
                                    </div>
                                  </div>
                                </div>
                              ),
                            )}
                          </div>
                        )}
                      </div>

                      <p className="text-xs text-zinc-600">
                        Generated at {formatDate(structuredResult.generated_at)}
                      </p>
                    </>
                  )}
                </>
              )}
            </section>
          </div>
        </>
      )}
    </div>
  );
}