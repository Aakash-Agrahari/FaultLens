import {
  Activity,
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  BrainCircuit,
  Check,
  CheckCircle2,
  Clock3,
  Code2,
  Copy,
  Database,
  FileText,
  Lightbulb,
  RefreshCw,
  ShieldAlert,
  Sparkles,
  Terminal,
  Workflow,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import axios from "axios";
import { incidentsService } from "@/services/incidents.service";
import type { Incident } from "@/types/api";

const severityStyles: Record<string, string> = {
  critical: "border-red-500/20 bg-red-500/10 text-red-400",
  high: "border-orange-500/20 bg-orange-500/10 text-orange-400",
  medium: "border-amber-500/20 bg-amber-500/10 text-amber-400",
  low: "border-blue-500/20 bg-blue-500/10 text-blue-400",
};

const statusStyles: Record<string, string> = {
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

    if (error.response.status === 404) {
      return "This incident does not exist or is no longer available.";
    }
  }

  return "Something went wrong while loading this incident.";
}

function SectionHeading({
  icon: Icon,
  title,
  description,
}: {
  icon: typeof Activity;
  title: string;
  description: string;
}) {
  return (
    <div className="mb-5 flex items-center gap-3">
      <div className="flex h-9 w-9 items-center justify-center rounded-lg border border-white/[0.07] bg-white/[0.035] text-blue-400">
        <Icon size={17} />
      </div>

      <div>
        <h2 className="text-sm font-semibold text-zinc-100">{title}</h2>
        <p className="mt-1 text-xs text-zinc-500">{description}</p>
      </div>
    </div>
  );
}

export default function IncidentDetails() {
  const navigate = useNavigate();
  const { id } = useParams();

  const [incident, setIncident] = useState<Incident | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState("");

  const loadIncident = useCallback(
    async (showLoading = true) => {
      if (!id) {
        setError("Invalid incident ID.");
        setLoading(false);
        return;
      }

      if (showLoading) {
        setLoading(true);
      }

      setError("");

      try {
        const data = await incidentsService.getById(id);
        setIncident(data);
      } catch (err) {
        if (showLoading) {
          setIncident(null);
        }

        setError(getErrorMessage(err));
      } finally {
        if (showLoading) {
          setLoading(false);
        }
      }
    },
    [id],
  );

  useEffect(() => {
    void loadIncident();
  }, [loadIncident]);

  const refreshIncident = async () => {
    setRefreshing(true);
    await loadIncident(false);
    setRefreshing(false);
  };

  const copyIncidentId = async () => {
    if (!incident) return;

    try {
      await navigator.clipboard.writeText(String(incident.id));
      setCopied(true);

      window.setTimeout(() => {
        setCopied(false);
      }, 2000);
    } catch {
      setCopied(false);
    }
  };

  if (loading) {
    return (
      <div className="mx-auto w-full max-w-[1600px] space-y-7 px-6 py-8 md:px-9">
        <button
          onClick={() => navigate("/incidents")}
          className="flex items-center gap-2 text-xs text-zinc-500 transition hover:text-white"
        >
          <ArrowLeft size={14} />
          Back to incidents
        </button>

        <div className="space-y-4">
          <div className="h-5 w-32 animate-pulse rounded bg-white/[0.06]" />
          <div className="h-8 w-2/3 animate-pulse rounded bg-white/[0.06]" />
          <div className="h-4 w-1/2 animate-pulse rounded bg-white/[0.06]" />
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {[1, 2, 3, 4].map((item) => (
            <div
              key={item}
              className="h-28 animate-pulse rounded-xl border border-white/[0.07] bg-[#14151b]"
            />
          ))}
        </div>

        <div className="h-80 animate-pulse rounded-xl border border-white/[0.07] bg-[#14151b]" />
      </div>
    );
  }

  if (error || !incident) {
    return (
      <div className="flex min-h-[65vh] flex-col items-center justify-center px-6 text-center">
        <AlertCircle size={30} className="mb-4 text-zinc-500" />

        <h1 className="text-lg font-semibold text-white">
          Unable to load incident
        </h1>

        <p className="mt-2 max-w-md text-sm text-zinc-500">
          {error || "This incident is unavailable."}
        </p>

        <div className="mt-5 flex gap-3">
          <button
            onClick={() => navigate("/incidents")}
            className="rounded-lg border border-white/10 px-4 py-2 text-xs text-zinc-300 transition hover:bg-white/[0.05]"
          >
            Back to incidents
          </button>

          <button
            onClick={() => void loadIncident()}
            className="flex items-center gap-2 rounded-lg bg-blue-500 px-4 py-2 text-xs font-medium text-white transition hover:bg-blue-400"
          >
            <RefreshCw size={13} />
            Retry
          </button>
        </div>
      </div>
    );
  }

  const timeline = [
    {
      title: "Incident created",
      description: "Incident record created in the FaultLens workspace.",
      time: formatDate(incident.created_at),
      icon: FileText,
      color: "text-blue-400",
    },
  ];

  const cards = [
    {
      label: "Affected service",
      value: "Not identified",
      icon: Activity,
      color: "text-blue-400",
    },
    {
      label: "Severity",
      value: incident.severity,
      icon: AlertCircle,
      color: "text-red-400",
    },
    {
      label: "Current status",
      value: incident.status,
      icon: Clock3,
      color: "text-violet-400",
    },
    {
      label: "Created",
      value: formatDate(incident.created_at),
      icon: CheckCircle2,
      color: "text-emerald-400",
    },
  ];

  return (
    <div className="mx-auto w-full max-w-[1600px] space-y-7 px-6 py-8 md:px-9">
      <div>
        <button
          onClick={() => navigate("/incidents")}
          className="mb-6 flex items-center gap-2 text-xs text-zinc-500 transition hover:text-white"
        >
          <ArrowLeft size={14} />
          Back to incidents
        </button>

        <div className="mb-3 flex flex-wrap items-center gap-2 text-xs text-zinc-500">
          <span>Workspace</span>
          <span>/</span>

          <button
            onClick={() => navigate("/incidents")}
            className="hover:text-zinc-300"
          >
            Incidents
          </button>

          <span>/</span>
          <span className="text-blue-400">{incident.id}</span>
        </div>

        <div className="flex flex-col justify-between gap-5 lg:flex-row lg:items-start">
          <div className="min-w-0">
            <div className="mb-3 flex flex-wrap items-center gap-2">
              <span
                className={`rounded-md border px-2.5 py-1 text-[10px] font-semibold ${
                  severityStyles[incident.severity] ||
                  "border-zinc-500/20 bg-zinc-500/10 text-zinc-400"
                }`}
              >
                {incident.severity} severity
              </span>

              <span
                className={`text-xs font-medium ${
                  statusStyles[incident.status] || "text-zinc-400"
                }`}
              >
                {incident.status}
              </span>

              <button
                type="button"
                onClick={copyIncidentId}
                title="Copy incident ID"
                className="inline-flex items-center gap-1.5 text-xs text-zinc-500 transition hover:text-zinc-200"
              >
                {incident.id}
                {copied ? (
                  <Check size={12} className="text-emerald-400" />
                ) : (
                  <Copy size={12} />
                )}
              </button>
            </div>

            <h1 className="text-2xl font-semibold tracking-tight text-white">
              {incident.title}
            </h1>

            <p className="mt-2 max-w-2xl text-sm leading-6 text-zinc-500">
              {incident.description || "No description provided."}
            </p>
          </div>

          <div className="flex shrink-0 flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => void refreshIncident()}
              disabled={refreshing}
              className="flex items-center gap-2 rounded-lg border border-white/10 px-3.5 py-2.5 text-xs font-medium text-zinc-300 transition hover:bg-white/[0.05] disabled:cursor-not-allowed disabled:opacity-50"
            >
              <RefreshCw
                size={14}
                className={refreshing ? "animate-spin" : ""}
              />
              {refreshing ? "Refreshing" : "Refresh"}
            </button>

            <button
              onClick={() => navigate("/investigations")}
              className="flex items-center gap-2 rounded-lg border border-white/10 px-3.5 py-2.5 text-xs font-medium text-zinc-300 transition hover:bg-white/[0.05]"
            >
              <BrainCircuit size={15} />
              Investigations
            </button>

            <button
              onClick={() => navigate("/approvals")}
              className="flex items-center gap-2 rounded-lg bg-blue-500 px-3.5 py-2.5 text-xs font-medium text-white transition hover:bg-blue-400"
            >
              <ShieldAlert size={15} />
              Remediation
            </button>
          </div>
        </div>

        {error && (
          <p className="mt-3 text-xs text-amber-400">
            Refresh failed: {error}
          </p>
        )}
      </div>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {cards.map((item) => {
          const Icon = item.icon;

          return (
            <div
              key={item.label}
              className="rounded-xl border border-white/[0.07] bg-[#14151b] p-4"
            >
              <div className="flex items-center justify-between">
                <p className="text-xs text-zinc-500">{item.label}</p>
                <Icon size={16} className={item.color} />
              </div>

              <p className="mt-4 truncate text-sm font-semibold text-zinc-100">
                {item.value}
              </p>
            </div>
          );
        })}
      </div>

      <div className="grid gap-5 xl:grid-cols-[1.55fr_1fr]">
        <div className="space-y-5">
          <section className="rounded-xl border border-white/[0.07] bg-[#14151b] p-5">
            <SectionHeading
              icon={BrainCircuit}
              title="AI investigation"
              description="Root-cause intelligence and evidence"
            />

            <div className="rounded-lg border border-violet-500/15 bg-violet-500/[0.045] p-4">
              <div className="flex items-center gap-2">
                <Sparkles size={16} className="text-violet-400" />

                <span className="text-xs font-semibold text-violet-300">
                  Investigation not yet executed
                </span>
              </div>

              <p className="mt-3 text-sm leading-6 text-zinc-400">
                AI investigation has not been executed for this incident.
                Once investigation is started, FaultLens can present its
                findings and supporting evidence here.
              </p>

              <div className="mt-4 flex flex-wrap gap-2">
                {["Log correlation", "Metric analysis", "Trace analysis"].map(
                  (item) => (
                    <span
                      key={item}
                      className="rounded-md border border-white/[0.07] bg-white/[0.025] px-2.5 py-1.5 text-[10px] text-zinc-500"
                    >
                      {item}
                    </span>
                  ),
                )}
              </div>
            </div>

            <div className="mt-5 grid gap-3 sm:grid-cols-2">
              <div className="rounded-lg border border-white/[0.06] bg-white/[0.02] p-4">
                <div className="mb-3 flex items-center gap-2 text-zinc-400">
                  <Lightbulb size={15} />
                  <span className="text-xs font-medium">
                    Probable root cause
                  </span>
                </div>

                <p className="text-xs leading-5 text-zinc-500">
                  No root-cause findings are available yet.
                </p>
              </div>

              <div className="rounded-lg border border-white/[0.06] bg-white/[0.02] p-4">
                <div className="mb-3 flex items-center gap-2 text-zinc-400">
                  <ShieldAlert size={15} />
                  <span className="text-xs font-medium">Confidence</span>
                </div>

                <p className="text-xs leading-5 text-zinc-500">
                  Not available — investigation has not run.
                </p>
              </div>
            </div>
          </section>

          <section className="rounded-xl border border-white/[0.07] bg-[#14151b] p-5">
            <SectionHeading
              icon={Terminal}
              title="Related logs"
              description="Application events associated with this incident"
            />

            <div className="rounded-lg border border-dashed border-white/10 bg-white/[0.015] px-4 py-8 text-center">
              <Code2 size={22} className="mx-auto mb-3 text-zinc-600" />

              <p className="text-xs font-medium text-zinc-300">
                No logs available
              </p>

              <p className="mx-auto mt-2 max-w-sm text-xs leading-5 text-zinc-500">
                No log entries are currently displayed for this incident.
              </p>
            </div>
          </section>
        </div>

        <div className="space-y-5">
          <section className="rounded-xl border border-white/[0.07] bg-[#14151b] p-5">
            <SectionHeading
              icon={Workflow}
              title="Incident timeline"
              description="Recorded incident activity"
            />

            <div className="relative ml-2 space-y-6 border-l border-white/10 pl-6">
              {timeline.map((event) => {
                const Icon = event.icon;

                return (
                  <div key={event.title} className="relative">
                    <div className="absolute -left-[33px] flex h-4 w-4 items-center justify-center rounded-full border border-white/10 bg-[#14151b]">
                      <Icon size={9} className={event.color} />
                    </div>

                    <p className="text-xs font-medium text-zinc-200">
                      {event.title}
                    </p>

                    <p className="mt-1 text-[11px] leading-5 text-zinc-500">
                      {event.description}
                    </p>

                    <p className="mt-2 text-[10px] text-zinc-600">
                      {event.time}
                    </p>
                  </div>
                );
              })}
            </div>
          </section>

          <section className="rounded-xl border border-white/[0.07] bg-[#14151b] p-5">
            <SectionHeading
              icon={Database}
              title="Affected resources"
              description="Services and infrastructure"
            />

            <div className="rounded-lg border border-dashed border-white/10 bg-white/[0.015] px-4 py-7 text-center">
              <Activity size={21} className="mx-auto mb-3 text-zinc-600" />

              <p className="text-xs font-medium text-zinc-300">
                No resource information
              </p>

              <p className="mt-2 text-xs leading-5 text-zinc-500">
                Affected services and infrastructure have not been linked to
                this incident yet.
              </p>
            </div>
          </section>

          <section className="rounded-xl border border-blue-500/15 bg-blue-500/[0.045] p-5">
            <div className="flex items-center gap-2">
              <Sparkles size={16} className="text-blue-400" />

              <h3 className="text-xs font-semibold text-zinc-200">
                Next step
              </h3>
            </div>

            <p className="mt-2 text-xs leading-5 text-zinc-400">
              Connect application telemetry to enable automated detection,
              investigation and evidence-backed remediation.
            </p>

            <button
              onClick={() => navigate("/investigations")}
              className="mt-4 flex items-center gap-2 text-xs font-medium text-blue-400 transition hover:text-blue-300"
            >
              Explore investigations
              <ArrowRight size={14} />
            </button>
          </section>
        </div>
      </div>
    </div>
  );
}