import {
  Activity,
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  BrainCircuit,
  CheckCircle2,
  Clock3,
  Code2,
  Database,
  FileText,
  Lightbulb,
  ShieldAlert,
  Sparkles,
  Terminal,
  Workflow,
} from "lucide-react";
import { useLocation, useNavigate, useParams } from "react-router-dom";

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

const sampleIncidents: Incident[] = [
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
  Critical: "border-red-500/20 bg-red-500/10 text-red-400",
  High: "border-orange-500/20 bg-orange-500/10 text-orange-400",
  Medium: "border-amber-500/20 bg-amber-500/10 text-amber-400",
  Low: "border-blue-500/20 bg-blue-500/10 text-blue-400",
};

const statusStyles: Record<Status, string> = {
  Open: "text-rose-400",
  Investigating: "text-violet-400",
  Resolved: "text-emerald-400",
};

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
  const location = useLocation();
  const { id } = useParams();

  const passedIncident = location.state?.incident as Incident | undefined;

  const incident =
    passedIncident?.id === id
      ? passedIncident
      : sampleIncidents.find((item) => item.id === id);

  if (!incident) {
    return (
      <div className="flex min-h-[65vh] flex-col items-center justify-center px-6 text-center">
        <AlertCircle size={30} className="mb-4 text-zinc-500" />
        <h1 className="text-lg font-semibold text-white">
          Incident not found
        </h1>
        <p className="mt-2 text-sm text-zinc-500">
          This incident may no longer exist or its details are unavailable.
        </p>
        <button
          onClick={() => navigate("/incidents")}
          className="mt-5 rounded-lg border border-white/10 px-4 py-2 text-xs text-zinc-300 hover:bg-white/[0.05]"
        >
          Back to incidents
        </button>
      </div>
    );
  }

  const timeline = [
    {
      title: "Incident detected",
      description: "An abnormal application behaviour was identified.",
      time: incident.createdAt,
      icon: AlertCircle,
      color: "text-red-400",
    },
    {
      title: "Incident created",
      description: "Incident record created in the FaultLens workspace.",
      time: incident.createdAt,
      icon: FileText,
      color: "text-blue-400",
    },
    {
      title: "Investigation pending",
      description: "Telemetry correlation and AI root-cause analysis are not yet connected.",
      time: "Awaiting integration",
      icon: BrainCircuit,
      color: "text-violet-400",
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
                className={`rounded-md border px-2.5 py-1 text-[10px] font-semibold ${severityStyles[incident.severity]}`}
              >
                {incident.severity} severity
              </span>
              <span className={`text-xs font-medium ${statusStyles[incident.status]}`}>
                {incident.status}
              </span>
              <span className="text-xs text-zinc-600">{incident.id}</span>
            </div>

            <h1 className="text-2xl font-semibold tracking-tight text-white">
              {incident.title}
            </h1>

            <p className="mt-2 max-w-2xl text-sm leading-6 text-zinc-500">
              {incident.description}
            </p>
          </div>

          <div className="flex shrink-0 items-center gap-2">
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
      </div>

      <div className="flex flex-wrap items-center gap-2 rounded-xl border border-amber-500/15 bg-amber-500/[0.045] px-4 py-3">
        <AlertCircle size={15} className="shrink-0 text-amber-400" />
        <span className="text-xs text-amber-300">
          DEMO DATA — Investigation results and telemetry below are illustrative,
          not actual findings from your application.
        </span>
      </div>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {[
          {
            label: "Affected service",
            value: incident.service,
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
            label: "Detected",
            value: incident.createdAt,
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
                Once telemetry ingestion and the AI investigation pipeline are
                connected, FaultLens will correlate application logs, metrics
                and traces to identify probable root causes.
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
                  <span className="text-xs font-medium">Probable root cause</span>
                </div>
                <p className="text-xs leading-5 text-zinc-500">
                  Awaiting telemetry and investigation evidence.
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
                No live logs connected
              </p>
              <p className="mx-auto mt-2 max-w-sm text-xs leading-5 text-zinc-500">
                Logs will appear here after your application is connected to
                FaultLens telemetry ingestion.
              </p>
            </div>
          </section>
        </div>

        <div className="space-y-5">
          <section className="rounded-xl border border-white/[0.07] bg-[#14151b] p-5">
            <SectionHeading
              icon={Workflow}
              title="Incident timeline"
              description="Incident lifecycle and activity"
            />

            <div className="relative ml-2 space-y-6 border-l border-white/10 pl-6">
              {timeline.map((event, index) => {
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
                    {index === 0 && (
                      <span className="mt-2 inline-block rounded border border-amber-500/15 bg-amber-500/[0.06] px-2 py-1 text-[9px] text-amber-400">
                        Sample event
                      </span>
                    )}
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

            <div className="flex items-center gap-3 rounded-lg border border-white/[0.06] bg-white/[0.02] p-3">
              <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-blue-500/10 text-blue-400">
                <Activity size={17} />
              </div>
              <div className="min-w-0 flex-1">
                <p className="truncate text-xs font-medium text-zinc-200">
                  {incident.service}
                </p>
                <p className="mt-1 text-[10px] text-zinc-500">
                  Affected service
                </p>
              </div>
              <span className="rounded-md border border-amber-500/15 bg-amber-500/10 px-2 py-1 text-[9px] text-amber-400">
                Sample
              </span>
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