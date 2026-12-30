import type { LucideIcon } from "lucide-react";

interface StatCardProps {
  title: string;
  value: string;
  description: string;
  icon: LucideIcon;
  accent: string;
}

export default function StatCard({
  title,
  value,
  description,
  icon: Icon,
  accent,
}: StatCardProps) {
  return (
    <div className="rounded-xl border border-white/[0.07] bg-[#14151b] p-5 transition-colors hover:border-white/[0.13]">
      <div className="flex items-start justify-between">
        <p className="text-[13px] font-medium text-zinc-400">{title}</p>

        <div
          className={`flex h-9 w-9 items-center justify-center rounded-lg ${accent}`}
        >
          <Icon size={18} strokeWidth={1.8} />
        </div>
      </div>

      <div className="mt-5">
        <h2 className="text-[30px] font-semibold tracking-tight text-zinc-100">
          {value}
        </h2>
      </div>

      <p className="mt-2 text-[11px] text-zinc-500">{description}</p>
    </div>
  );
}