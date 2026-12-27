import type { LucideIcon } from "lucide-react";
import { ArrowDownRight, ArrowUpRight, Minus } from "lucide-react";

interface StatCardProps {
  title: string;
  value: string;
  change: string;
  description: string;
  icon: LucideIcon;
  direction: "up" | "down" | "neutral";
  sentiment: "positive" | "negative" | "neutral";
  accent: string;
}

export default function StatCard({
  title,
  value,
  change,
  description,
  icon: Icon,
  direction,
  sentiment,
  accent,
}: StatCardProps) {
  const TrendIcon =
    direction === "up"
      ? ArrowUpRight
      : direction === "down"
        ? ArrowDownRight
        : Minus;

  const trendColor =
    sentiment === "positive"
      ? "bg-emerald-400/10 text-emerald-400"
      : sentiment === "negative"
        ? "bg-red-400/10 text-red-400"
        : "bg-zinc-400/10 text-zinc-400";

  return (
    <div className="rounded-xl border border-white/[0.07] bg-[#14151b] p-5 transition-colors hover:border-white/[0.13]">
      <div className="flex items-start justify-between">
        <p className="text-[13px] font-medium text-zinc-400">{title}</p>
        <div className={`flex h-9 w-9 items-center justify-center rounded-lg ${accent}`}>
          <Icon size={18} strokeWidth={1.8} />
        </div>
      </div>

      <div className="mt-5 flex items-end justify-between gap-2">
        <h2 className="text-[30px] font-semibold tracking-tight text-zinc-100">
          {value}
        </h2>

        <span className={`mb-1 inline-flex items-center gap-1 rounded-md px-2 py-1 text-[11px] font-medium ${trendColor}`}>
          <TrendIcon size={12} />
          {change}
        </span>
      </div>

      <p className="mt-2 text-[11px] text-zinc-500">{description}</p>
    </div>
  );
}
