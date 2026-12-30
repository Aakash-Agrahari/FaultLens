import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import type { Incident, IncidentSeverity } from "@/types/api";

interface SeverityChartProps {
  incidents: Incident[];
}

const severityConfig: {
  name: string;
  value: IncidentSeverity;
  color: string;
}[] = [
  { name: "Critical", value: "critical", color: "#f87171" },
  { name: "High", value: "high", color: "#fb923c" },
  { name: "Medium", value: "medium", color: "#fbbf24" },
  { name: "Low", value: "low", color: "#60a5fa" },
];

function SeverityTooltip({
  active,
  payload,
}: {
  active?: boolean;
  payload?: Array<{ name: string; value: number }>;
}) {
  if (!active || !payload?.length) return null;

  return (
    <div className="rounded-lg border border-white/10 bg-[#1b1c24] px-3 py-2 shadow-xl">
      <p className="text-xs text-zinc-300">{payload[0].name}</p>
      <p className="mt-1 text-sm font-semibold text-white">
        {payload[0].value} incidents
      </p>
    </div>
  );
}

export default function SeverityChart({
  incidents,
}: SeverityChartProps) {
  const data = severityConfig.map((item) => ({
    name: item.name,
    value: incidents.filter(
      (incident) => incident.severity === item.value,
    ).length,
    color: item.color,
  }));

  const total = incidents.length;

  return (
    <section className="rounded-xl border border-white/[0.07] bg-[#14151b] p-5">
      <div>
        <h3 className="text-sm font-semibold text-zinc-100">
          Severity breakdown
        </h3>
        <p className="mt-1 text-xs text-zinc-500">
          Incidents grouped by severity
        </p>
      </div>

      <div className="relative mx-auto mt-3 h-[190px] w-full max-w-[260px]">
        {total === 0 ? (
          <div className="flex h-full items-center justify-center text-xs text-zinc-500">
            No severity data available.
          </div>
        ) : (
          <>
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={data}
                  dataKey="value"
                  nameKey="name"
                  innerRadius={61}
                  outerRadius={82}
                  paddingAngle={4}
                  stroke="none"
                  cornerRadius={4}
                >
                  {data.map((item) => (
                    <Cell key={item.name} fill={item.color} />
                  ))}
                </Pie>

                <Tooltip content={<SeverityTooltip />} />
              </PieChart>
            </ResponsiveContainer>

            <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
              <span className="text-3xl font-semibold tracking-tight text-white">
                {total}
              </span>
              <span className="mt-1 text-[10px] text-zinc-500">
                Total incidents
              </span>
            </div>
          </>
        )}
      </div>

      <div className="mt-3 grid grid-cols-2 gap-x-4 gap-y-3">
        {data.map((item) => (
          <div
            key={item.name}
            className="flex items-center justify-between gap-2"
          >
            <span className="flex items-center gap-2 text-xs text-zinc-400">
              <span
                className="h-2 w-2 shrink-0 rounded-full"
                style={{ backgroundColor: item.color }}
              />
              {item.name}
            </span>

            <span className="text-xs font-medium text-zinc-200">
              {item.value}
            </span>
          </div>
        ))}
      </div>
    </section>
  );
}