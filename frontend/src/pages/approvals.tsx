import { useCallback, useEffect, useMemo, useState } from "react";
import {
  AlertCircle,
  ArrowDownLeft,
  ArrowUpRight,
  Check,
  CheckCircle2,
  Clock3,
  FileCode2,
  LoaderCircle,
  RefreshCw,
  ShieldCheck,
  X,
} from "lucide-react";
import { Link } from "react-router-dom";
import { approvalsService } from "@/services/approvals.service";
import type { ApprovalRequest } from "@/types/api";

function formatDate(value: string) {
  return new Date(value).toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

function getTimeRemaining(value: string) {
  const remaining = new Date(value).getTime() - Date.now();

  if (remaining <= 0) return "Expired";

  const hours = Math.floor(remaining / 3_600_000);
  const minutes = Math.floor((remaining % 3_600_000) / 60_000);

  if (hours >= 24) {
    const days = Math.floor(hours / 24);
    return `${days}d ${hours % 24}h remaining`;
  }

  if (hours > 0) return `${hours}h ${minutes}m remaining`;

  return `${minutes}m remaining`;
}

function getErrorMessage(error: unknown) {
  const message = (
    error as {
      response?: { data?: { detail?: string } };
      message?: string;
    }
  )?.response?.data?.detail;

  return message || (error as Error)?.message || "Something went wrong.";
}

function formatToolName(value: string) {
  return value.replace(/[_-]/g, " ").replace(/\b\w/g, (char) =>
    char.toUpperCase(),
  );
}

export default function Approvals() {
  const [approvals, setApprovals] = useState<ApprovalRequest[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [selectedApproval, setSelectedApproval] =
    useState<ApprovalRequest | null>(null);

  const [search, setSearch] = useState("");
  const [reason, setReason] = useState("");

  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] = useState(false);
  const [actionLoading, setActionLoading] = useState(false);

  const [error, setError] = useState("");
  const [detailError, setDetailError] = useState("");
  const [actionError, setActionError] = useState("");

  const loadApprovals = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const data = await approvalsService.getPending();

      setApprovals(data);

      setSelectedId((current) => {
        if (current && data.some((item) => item.id === current)) {
          return current;
        }

        return data[0]?.id ?? null;
      });
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadApprovals();
  }, [loadApprovals]);

  useEffect(() => {
    if (!selectedId) {
      setSelectedApproval(null);
      return;
    }

    let active = true;

    async function loadDetails() {
      setDetailLoading(true);
      setDetailError("");
      setActionError("");
      setReason("");

      try {
        const data = await approvalsService.getById(selectedId!);

        if (active) {
          setSelectedApproval(data);
        }
      } catch (err) {
        if (active) {
          setDetailError(getErrorMessage(err));
          setSelectedApproval(null);
        }
      } finally {
        if (active) {
          setDetailLoading(false);
        }
      }
    }

    void loadDetails();

    return () => {
      active = false;
    };
  }, [selectedId]);

  const filteredApprovals = useMemo(() => {
    const query = search.trim().toLowerCase();

    if (!query) return approvals;

    return approvals.filter((item) =>
      [
        item.tool_name,
        item.id,
        item.incident_id,
        item.tool_call_id,
      ].some((value) => value.toLowerCase().includes(query)),
    );
  }, [approvals, search]);

  const handleDecision = async (decision: "approve" | "reject") => {
    if (!selectedApproval || actionLoading) return;

    setActionLoading(true);
    setActionError("");

    try {
      if (decision === "approve") {
        await approvalsService.approve(selectedApproval.id, {
          reason: reason.trim() || null,
        });
      } else {
        await approvalsService.reject(selectedApproval.id, {
          reason: reason.trim() || null,
        });
      }

      const remaining = approvals.filter(
        (item) => item.id !== selectedApproval.id,
      );

      setApprovals(remaining);
      setSelectedId(remaining[0]?.id ?? null);
      setSelectedApproval(null);
      setReason("");
    } catch (err) {
      setActionError(getErrorMessage(err));
    } finally {
      setActionLoading(false);
    }
  };

  return (
    <div className="mx-auto w-full max-w-[1600px] px-5 py-7 md:px-8 md:py-9">
      <div className="mb-8 flex flex-col justify-between gap-5 sm:flex-row sm:items-end">
        <div>
          <div className="mb-3 flex items-center gap-2 text-xs font-medium text-blue-400">
            <ShieldCheck size={15} />
            INVESTIGATION GOVERNANCE
          </div>

          <h1 className="text-2xl font-semibold tracking-tight text-white md:text-3xl">
            Approval Center
          </h1>

          <p className="mt-2 max-w-xl text-sm leading-6 text-zinc-500">
            Review proposed investigation actions before they are allowed to
            execute.
          </p>
        </div>

        <button
          onClick={() => void loadApprovals()}
          disabled={loading}
          className="flex h-9 items-center justify-center gap-2 self-start rounded-lg border border-white/10 bg-white/[0.03] px-3 text-xs font-medium text-zinc-300 transition hover:bg-white/[0.07] disabled:opacity-50 sm:self-auto"
        >
          <RefreshCw
            size={14}
            className={loading ? "animate-spin" : ""}
          />
          Refresh
        </button>
      </div>

      <div className="mb-6 grid gap-3 sm:grid-cols-2">
        <div className="rounded-xl border border-white/[0.07] bg-[#121319] p-4">
          <div className="flex items-center justify-between">
            <span className="text-xs text-zinc-500">Pending requests</span>
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-amber-400/10 text-amber-400">
              <Clock3 size={16} />
            </div>
          </div>
          <p className="mt-3 text-2xl font-semibold tabular-nums text-white">
            {loading ? "—" : approvals.length}
          </p>
          <p className="mt-1 text-[11px] text-zinc-600">
            Awaiting your decision
          </p>
        </div>

        <div className="rounded-xl border border-white/[0.07] bg-[#121319] p-4">
          <div className="flex items-center justify-between">
            <span className="text-xs text-zinc-500">Governance status</span>
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-400/10 text-emerald-400">
              <ShieldCheck size={16} />
            </div>
          </div>
          <p className="mt-3 text-lg font-semibold text-white">
            Human review enabled
          </p>
          <p className="mt-1 text-[11px] text-zinc-600">
            Proposed actions require a decision
          </p>
        </div>
      </div>

      {error && (
        <div className="mb-5 flex items-start gap-3 rounded-xl border border-red-500/20 bg-red-500/[0.06] p-4">
          <AlertCircle size={17} className="mt-0.5 shrink-0 text-red-400" />
          <div className="min-w-0 flex-1">
            <p className="text-sm font-medium text-red-300">
              Unable to load approval requests
            </p>
            <p className="mt-1 text-xs text-red-300/70">{error}</p>
          </div>
          <button
            onClick={() => void loadApprovals()}
            className="text-xs font-medium text-red-300 hover:text-white"
          >
            Retry
          </button>
        </div>
      )}

      <div className="grid min-h-[580px] gap-5 xl:grid-cols-[360px_minmax(0,1fr)]">
        <section className="overflow-hidden rounded-xl border border-white/[0.07] bg-[#121319]">
          <div className="border-b border-white/[0.07] p-4">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-sm font-semibold text-zinc-200">
                Request queue
              </h2>
              <span className="rounded-md border border-white/[0.08] px-2 py-1 text-[10px] text-zinc-500">
                {approvals.length} pending
              </span>
            </div>

            <input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search tool, ID or incident..."
              className="h-9 w-full rounded-lg border border-white/[0.08] bg-[#0d0e13] px-3 text-xs text-zinc-200 outline-none placeholder:text-zinc-600 focus:border-blue-500/40"
            />
          </div>

          <div className="max-h-[650px] overflow-y-auto">
            {loading && approvals.length === 0 ? (
              <div className="flex items-center justify-center gap-2 p-10 text-xs text-zinc-500">
                <LoaderCircle size={15} className="animate-spin" />
                Loading requests...
              </div>
            ) : filteredApprovals.length === 0 ? (
              <div className="px-6 py-14 text-center">
                <div className="mx-auto mb-3 flex h-10 w-10 items-center justify-center rounded-xl bg-white/[0.04] text-zinc-500">
                  <ShieldCheck size={19} />
                </div>
                <p className="text-sm font-medium text-zinc-300">
                  {search ? "No matching requests" : "All caught up"}
                </p>
                <p className="mt-1 text-xs leading-5 text-zinc-600">
                  {search
                    ? "Try another search term."
                    : "There are no pending approval requests right now."}
                </p>
              </div>
            ) : (
              filteredApprovals.map((approval) => {
                const selected = selectedId === approval.id;

                return (
                  <button
                    key={approval.id}
                    onClick={() => setSelectedId(approval.id)}
                    className={`w-full border-b border-white/[0.05] p-4 text-left transition ${
                      selected
                        ? "border-l-2 border-l-blue-400 bg-blue-500/[0.07]"
                        : "border-l-2 border-l-transparent hover:bg-white/[0.025]"
                    }`}
                  >
                    <div className="mb-2 flex items-center justify-between gap-2">
                      <span className="flex items-center gap-1.5 text-[10px] font-medium uppercase tracking-wider text-amber-400">
                        <Clock3 size={11} />
                        Pending
                      </span>
                      <span className="text-[10px] text-zinc-600">
                        {getTimeRemaining(approval.expires_at)}
                      </span>
                    </div>

                    <p className="truncate text-sm font-medium text-zinc-200">
                      {formatToolName(approval.tool_name)}
                    </p>

                    <p className="mt-1 truncate font-mono text-[10px] text-zinc-600">
                      {approval.id}
                    </p>

                    <div className="mt-3 flex items-center justify-between text-[10px] text-zinc-500">
                      <span>Incident</span>
                      <span className="font-mono">
                        {approval.incident_id.slice(0, 8)}
                      </span>
                    </div>
                  </button>
                );
              })
            )}
          </div>
        </section>

        <section className="min-w-0 overflow-hidden rounded-xl border border-white/[0.07] bg-[#121319]">
          {detailLoading ? (
            <div className="flex min-h-[580px] items-center justify-center gap-2 text-xs text-zinc-500">
              <LoaderCircle size={16} className="animate-spin" />
              Loading request details...
            </div>
          ) : detailError ? (
            <div className="flex min-h-[580px] flex-col items-center justify-center px-6 text-center">
              <AlertCircle size={24} className="mb-3 text-red-400" />
              <p className="text-sm font-medium text-zinc-200">
                Unable to load request
              </p>
              <p className="mt-2 max-w-sm text-xs text-zinc-500">
                {detailError}
              </p>
              <button
                onClick={() => setSelectedId(selectedId)}
                className="mt-5 rounded-lg border border-white/10 px-3 py-2 text-xs text-zinc-300 hover:bg-white/[0.05]"
              >
                Try again
              </button>
            </div>
          ) : selectedApproval ? (
            <>
              <div className="flex flex-col justify-between gap-4 border-b border-white/[0.07] p-5 sm:flex-row sm:items-start md:p-6">
                <div className="min-w-0">
                  <div className="mb-2 flex items-center gap-2">
                    <span className="rounded-md border border-amber-400/15 bg-amber-400/[0.07] px-2 py-1 text-[10px] font-medium text-amber-400">
                      PENDING REVIEW
                    </span>
                  </div>

                  <h2 className="text-lg font-semibold text-white">
                    {formatToolName(selectedApproval.tool_name)}
                  </h2>

                  <p className="mt-1 break-all font-mono text-[10px] text-zinc-600">
                    Request ID: {selectedApproval.id}
                  </p>
                </div>

                <div className="flex shrink-0 items-center gap-2 text-xs text-zinc-500">
                  <Clock3 size={14} className="text-amber-400" />
                  {getTimeRemaining(selectedApproval.expires_at)}
                </div>
              </div>

              <div className="space-y-6 p-5 md:p-6">
                <div className="grid gap-3 sm:grid-cols-2">
                  <div className="rounded-lg border border-white/[0.06] bg-[#0d0e13] p-3">
                    <p className="text-[10px] uppercase tracking-wider text-zinc-600">
                      Incident
                    </p>
                    <Link
                      to={`/incidents/${selectedApproval.incident_id}`}
                      className="mt-2 flex items-center gap-1.5 font-mono text-xs text-blue-400 hover:text-blue-300"
                    >
                      {selectedApproval.incident_id.slice(0, 13)}...
                      <ArrowUpRight size={12} />
                    </Link>
                  </div>

                  <div className="rounded-lg border border-white/[0.06] bg-[#0d0e13] p-3">
                    <p className="text-[10px] uppercase tracking-wider text-zinc-600">
                      Tool call ID
                    </p>
                    <p className="mt-2 truncate font-mono text-xs text-zinc-300">
                      {selectedApproval.tool_call_id}
                    </p>
                  </div>

                  <div className="rounded-lg border border-white/[0.06] bg-[#0d0e13] p-3">
                    <p className="text-[10px] uppercase tracking-wider text-zinc-600">
                      Created
                    </p>
                    <p className="mt-2 text-xs text-zinc-300">
                      {formatDate(selectedApproval.created_at)}
                    </p>
                  </div>

                  <div className="rounded-lg border border-white/[0.06] bg-[#0d0e13] p-3">
                    <p className="text-[10px] uppercase tracking-wider text-zinc-600">
                      Expires
                    </p>
                    <p className="mt-2 text-xs text-zinc-300">
                      {formatDate(selectedApproval.expires_at)}
                    </p>
                  </div>
                </div>

                <div>
                  <div className="mb-3 flex items-center gap-2">
                    <FileCode2 size={15} className="text-blue-400" />
                    <h3 className="text-xs font-semibold text-zinc-200">
                      Proposed tool arguments
                    </h3>
                  </div>

                  <pre className="max-h-[300px] overflow-auto rounded-lg border border-white/[0.07] bg-[#0b0c10] p-4 font-mono text-xs leading-6 text-zinc-300">
                    {JSON.stringify(selectedApproval.arguments, null, 2)}
                  </pre>
                </div>

                <div>
                  <label
                    htmlFor="approval-reason"
                    className="mb-2 block text-xs font-semibold text-zinc-200"
                  >
                    Decision reason
                    <span className="ml-2 font-normal text-zinc-600">
                      Optional
                    </span>
                  </label>

                  <textarea
                    id="approval-reason"
                    value={reason}
                    onChange={(event) => setReason(event.target.value)}
                    maxLength={2000}
                    rows={3}
                    placeholder="Add context for your decision..."
                    className="w-full resize-y rounded-lg border border-white/[0.08] bg-[#0d0e13] p-3 text-xs leading-5 text-zinc-200 outline-none placeholder:text-zinc-600 focus:border-blue-500/40"
                  />

                  <p className="mt-1 text-right text-[10px] text-zinc-600">
                    {reason.length}/2000
                  </p>
                </div>

                {actionError && (
                  <div className="flex items-start gap-2 rounded-lg border border-red-500/20 bg-red-500/[0.06] p-3 text-xs text-red-300">
                    <AlertCircle size={14} className="mt-0.5 shrink-0" />
                    {actionError}
                  </div>
                )}

                <div className="flex flex-col-reverse justify-end gap-2 border-t border-white/[0.07] pt-5 sm:flex-row">
                  <button
                    onClick={() => void handleDecision("reject")}
                    disabled={actionLoading}
                    className="flex h-10 items-center justify-center gap-2 rounded-lg border border-red-500/20 bg-red-500/[0.06] px-4 text-xs font-semibold text-red-400 transition hover:bg-red-500/[0.12] disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {actionLoading ? (
                      <LoaderCircle size={14} className="animate-spin" />
                    ) : (
                      <X size={14} />
                    )}
                    Reject request
                  </button>

                  <button
                    onClick={() => void handleDecision("approve")}
                    disabled={actionLoading}
                    className="flex h-10 items-center justify-center gap-2 rounded-lg bg-blue-500 px-4 text-xs font-semibold text-white transition hover:bg-blue-400 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {actionLoading ? (
                      <LoaderCircle size={14} className="animate-spin" />
                    ) : (
                      <Check size={14} />
                    )}
                    Approve request
                  </button>
                </div>
              </div>
            </>
          ) : (
            <div className="flex min-h-[580px] flex-col items-center justify-center px-6 text-center">
              <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl border border-emerald-400/10 bg-emerald-400/[0.06] text-emerald-400">
                {approvals.length === 0 ? (
                  <CheckCircle2 size={25} />
                ) : (
                  <ArrowDownLeft size={25} />
                )}
              </div>

              <h2 className="text-base font-semibold text-zinc-200">
                {approvals.length === 0
                  ? "No pending approvals"
                  : "Select an approval request"}
              </h2>

              <p className="mt-2 max-w-sm text-xs leading-6 text-zinc-500">
                {approvals.length === 0
                  ? "There are no actions waiting for your review. New requests will appear here."
                  : "Choose a request from the queue to review its proposed action."}
              </p>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}