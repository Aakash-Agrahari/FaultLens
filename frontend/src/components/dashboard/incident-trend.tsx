import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { Incident } from "@/types/api";

interface IncidentTrendProps {
  incidents: Incident[];
}

function CustomTooltip({
  active,
  payload,
  label,
}: {
  active?: boolean;
  payload?: Array<{ value: number; color: string }>;
  label?: string;
}) {
  if (!active || !payload?.length) return null;

  return (
    <div className="rounded-lg border border-white/10 bg-[#1b1c24] px-3 py-2.5 shadow-xl">
      <p className="mb-2 text-xs text-zinc-400">{label}</p>

      <div className="flex items-center justify-between gap-5">
        <span className="text-xs text-zinc-400">Created</span>
        <span className="text-xs font-semibold text-white">
          {payload[0].value}
        </span>
      </div>
    </div>
  );
}

export default function IncidentTrend({
  incidents,
}: IncidentTrendProps) {
  const today = new Date();

  const data = Array.from({ length: 14 }, (_, index) => {
    const date = new Date(today);
    date.setDate(today.getDate() - (13 - index));

    const dateKey = date.toLocaleDateString("en-CA");

    const count = incidents.filter((incident) => {
      const incidentDate = new Date(incident.created_at);

      return (
        !Number.isNaN(incidentDate.getTime()) &&
        incidentDate.toLocaleDateString("en-CA") === dateKey
      );
    }).length;

    return {
      day: date.toLocaleDateString("en-US", {
        month: "short",
        day: "numeric",
      }),
      incidents: count,
    };
  });

  return (
    <section className="rounded-xl border border-white/[0.07] bg-[#14151b] p-5">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h3 className="text-sm font-semibold text-zinc-100">
            Incident activity
          </h3>
          <p className="mt-1 text-xs text-zinc-500">
            Incidents created over the last 14 days
          </p>
        </div>

        <span className="flex items-center gap-2 text-[11px] text-zinc-400">
          <span className="h-2 w-2 rounded-full bg-blue-400" />
          Created
        </span>
      </div>

      {incidents.length === 0 ? (
        <div className="mt-7 flex h-[260px] items-center justify-center text-xs text-zinc-500">
          No incident activity available yet.
        </div>
      ) : (
        <div className="mt-7 h-[260px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart
              data={data}
              margin={{ top: 5, right: 5, left: -22, bottom: 0 }}
            >
              <defs>
                <linearGradient
                  id="createdGradient"
                  x1="0"
                  y1="0"
                  x2="0"
                  y2="1"
                >
                  <stop offset="0%" stopColor="#60a5fa" stopOpacity={0.22} />
                  <stop offset="95%" stopColor="#60a5fa" stopOpacity={0} />
                </linearGradient>
              </defs>

              <CartesianGrid
                stroke="rgba(255,255,255,0.055)"
                vertical={false}
                strokeDasharray="3 5"
              />

              <XAxis
                dataKey="day"
                axisLine={false}
                tickLine={false}
                tick={{ fill: "#71717a", fontSize: 10 }}
                tickMargin={12}
                interval={2}
              />

              <YAxis
                allowDecimals={false}
                axisLine={false}
                tickLine={false}
                tick={{ fill: "#71717a", fontSize: 10 }}
                tickMargin={8}
              />

              <Tooltip content={<CustomTooltip />} />

              <Area
                type="monotone"
                dataKey="incidents"
                name="Created"
                stroke="#60a5fa"
                strokeWidth={2}
                fill="url(#createdGradient)"
                activeDot={{
                  r: 4,
                  fill: "#60a5fa",
                  stroke: "#14151b",
                  strokeWidth: 2,
                }}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      )}
    </section>
  );
}