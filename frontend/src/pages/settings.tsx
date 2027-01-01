import { useCallback, useEffect, useState } from "react";
import {
  AlertCircle,
  CalendarDays,
  CheckCircle2,
  CircleUserRound,
  Copy,
  LogOut,
  Mail,
  RefreshCw,
  ShieldCheck,
} from "lucide-react";
import { useNavigate } from "react-router-dom";
import { authService } from "@/services/auth.service";
import type { User } from "@/types/api";

export default function Settings() {
  const navigate = useNavigate();

  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);

  const loadAccount = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const currentUser = await authService.getCurrentUser();
      setUser(currentUser);
    } catch {
      setError("Unable to load your account information.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAccount();
  }, [loadAccount]);

  const handleLogout = () => {
    authService.logout();
    navigate("/login", { replace: true });
  };

  const copyUserId = async () => {
    if (!user?.id) return;

    try {
      await navigator.clipboard.writeText(user.id);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      setError("Unable to copy the account ID.");
    }
  };

  const formatDate = (date: string) => {
    const parsed = new Date(date);

    if (Number.isNaN(parsed.getTime())) return "Unavailable";

    return parsed.toLocaleDateString(undefined, {
      day: "numeric",
      month: "long",
      year: "numeric",
    });
  };

  return (
    <div className="mx-auto max-w-5xl space-y-8 pb-10">
      <div>
        <p className="text-xs font-medium uppercase tracking-[0.18em] text-blue-400">
          Workspace
        </p>
        <h1 className="mt-2 text-2xl font-semibold tracking-tight text-white">
          Settings
        </h1>
        <p className="mt-2 text-sm text-zinc-500">
          Manage your account and session preferences.
        </p>
      </div>

      {loading ? (
        <div className="flex min-h-64 items-center justify-center rounded-xl border border-white/[0.07] bg-white/[0.02]">
          <div className="flex items-center gap-3 text-sm text-zinc-400">
            <RefreshCw size={16} className="animate-spin" />
            Loading account information...
          </div>
        </div>
      ) : error && !user ? (
        <div className="rounded-xl border border-red-400/15 bg-red-400/[0.04] p-6">
          <div className="flex items-center gap-3 text-sm text-red-300">
            <AlertCircle size={18} />
            {error}
          </div>
          <button
            onClick={() => void loadAccount()}
            className="mt-5 flex items-center gap-2 rounded-lg border border-white/10 px-4 py-2 text-xs font-medium text-zinc-300 transition hover:bg-white/[0.06]"
          >
            <RefreshCw size={14} />
            Try again
          </button>
        </div>
      ) : user ? (
        <>
          <section className="overflow-hidden rounded-xl border border-white/[0.07] bg-white/[0.02]">
            <div className="flex items-center gap-3 border-b border-white/[0.06] px-6 py-5">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-blue-400/15 bg-blue-400/10 text-blue-300">
                <CircleUserRound size={20} />
              </div>
              <div>
                <h2 className="text-sm font-semibold text-white">
                  Account information
                </h2>
                <p className="mt-1 text-xs text-zinc-500">
                  Your authenticated FaultLens account details.
                </p>
              </div>
            </div>

            <div className="divide-y divide-white/[0.06] px-6">
              <div className="flex items-center justify-between gap-4 py-5">
                <div className="flex items-center gap-3">
                  <Mail size={17} className="text-zinc-500" />
                  <div>
                    <p className="text-xs text-zinc-500">Email address</p>
                    <p className="mt-1 text-sm text-zinc-200">
                      {user.email}
                    </p>
                  </div>
                </div>
                <span className="rounded-md border border-emerald-400/15 bg-emerald-400/[0.06] px-2.5 py-1 text-[10px] font-medium text-emerald-400">
                  Account
                </span>
              </div>

              <div className="flex items-center justify-between gap-4 py-5">
                <div className="flex items-center gap-3">
                  <CalendarDays size={17} className="text-zinc-500" />
                  <div>
                    <p className="text-xs text-zinc-500">Member since</p>
                    <p className="mt-1 text-sm text-zinc-200">
                      {formatDate(user.created_at)}
                    </p>
                  </div>
                </div>
              </div>

              <div className="flex items-center justify-between gap-4 py-5">
                <div className="flex min-w-0 items-center gap-3">
                  <ShieldCheck size={17} className="shrink-0 text-zinc-500" />
                  <div className="min-w-0">
                    <p className="text-xs text-zinc-500">Account ID</p>
                    <p className="mt-1 truncate font-mono text-xs text-zinc-300">
                      {user.id}
                    </p>
                  </div>
                </div>
                <button
                  onClick={() => void copyUserId()}
                  className="flex shrink-0 items-center gap-1.5 rounded-lg border border-white/10 px-3 py-2 text-xs text-zinc-400 transition hover:bg-white/[0.06] hover:text-white"
                >
                  {copied ? (
                    <CheckCircle2 size={13} />
                  ) : (
                    <Copy size={13} />
                  )}
                  {copied ? "Copied" : "Copy"}
                </button>
              </div>
            </div>
          </section>

          <section className="overflow-hidden rounded-xl border border-white/[0.07] bg-white/[0.02]">
            <div className="flex items-center gap-3 border-b border-white/[0.06] px-6 py-5">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-emerald-400/15 bg-emerald-400/10 text-emerald-400">
                <ShieldCheck size={20} />
              </div>
              <div>
                <h2 className="text-sm font-semibold text-white">
                  Session
                </h2>
                <p className="mt-1 text-xs text-zinc-500">
                  Current authentication session.
                </p>
              </div>
            </div>

            <div className="flex items-center justify-between gap-4 px-6 py-5">
              <div>
                <p className="text-sm font-medium text-zinc-200">
                  Authentication status
                </p>
                <p className="mt-1 text-xs text-zinc-500">
                  You are currently authenticated.
                </p>
              </div>
              <span className="flex items-center gap-1.5 rounded-full border border-emerald-400/15 bg-emerald-400/[0.06] px-3 py-1.5 text-xs text-emerald-400">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
                Active
              </span>
            </div>
          </section>

          <section className="overflow-hidden rounded-xl border border-red-400/15 bg-red-400/[0.025]">
            <div className="flex items-center gap-3 border-b border-red-400/10 px-6 py-5">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-red-400/15 bg-red-400/10 text-red-400">
                <LogOut size={19} />
              </div>
              <div>
                <h2 className="text-sm font-semibold text-white">
                  Sign out
                </h2>
                <p className="mt-1 text-xs text-zinc-500">
                  End your current FaultLens session on this browser.
                </p>
              </div>
            </div>

            <div className="flex flex-col justify-between gap-4 px-6 py-5 sm:flex-row sm:items-center">
              <p className="text-xs leading-5 text-zinc-500">
                You will need to sign in again to access your workspace.
              </p>
              <button
                onClick={handleLogout}
                className="flex items-center justify-center gap-2 rounded-lg border border-red-400/20 bg-red-400/[0.08] px-4 py-2.5 text-xs font-medium text-red-300 transition hover:bg-red-400/[0.15]"
              >
                <LogOut size={14} />
                Sign out
              </button>
            </div>
          </section>
        </>
      ) : null}
    </div>
  );
}