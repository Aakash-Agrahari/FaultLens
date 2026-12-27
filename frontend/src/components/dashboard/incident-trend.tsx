import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const data = [
  { day: "Dec 01", incidents: 12, resolved: 9 },
  { day: "Dec 03", incidents: 18, resolved: 14 },
  { day: "Dec 05", incidents: 14, resolved: 12 },
  { day: "Dec 07", incidents: 23, resolved: 18 },
  { day: "Dec 09", incidents: 19, resolved: 16 },
  { day: "Dec 11", incidents: 28, resolved: 22 },
  { day: "Dec 13", incidents: 21, resolved: 18 },
  { day: "Dec 15", incidents: 32, resolved: 26 },
  { day: "Dec 17", incidents: 25, resolved: 21 },
  { day: "Dec 19", incidents: 37, resolved: 30 },
  { day: "Dec 21", incidents: 29, resolved: 25 },
  { day: "Dec 23", incidents: 34, resolved: 28 },
  { day: "Dec 25", incidents: 24, resolved: 20 },
  { day: "Dec 27", incidents: 31, resolved: 26 },
];

function CustomTooltip({
  active,
  payload,
  label,
}: {
  active?: boolean;
  payload?: Array<{ name: string; value: number; color: string }>;
  label?: string;
}) {
  if (!active || !payload?.length) return null;

  return (
    <div className="rounded-lg border border-white/10 bg-[#1b1c24] px-3 py-2.5 shadow-xl">
      <p className="mb-2 text-xs text-zinc-400">{label}</p>
      {payload.map((item) => (
        <div key={item.name} className="flex items-center justify-between gap-5 py-0.5">
          <span className="flex items-center gap-2 text-xs text-zinc-400">
            <span className="h-2 w-2 rounded-full" style={{ background: item.color }} />
            {item.name}
          </span>
          <span className="text-xs font-semibold text-white">{item.value}</span>
        </div>
      ))}
    </div>
  );
}

export default function IncidentTrend() {
  return (
    <section className="rounded-xl border border-white/[0.07] bg-[#14151b] p-5">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h3 className="text-sm font-semibold text-zinc-100">
            Incident activity
          </h3>
          <p className="mt-1 text-xs text-zinc-500">
            Incident volume and resolution over time
          </p>
        </div>

        <div className="flex items-center gap-4">
          <span className="flex items-center gap-2 text-[11px] text-zinc-400">
            <span className="h-2 w-2 rounded-full bg-blue-400" />
            Created
          </span>
          <span className="flex items-center gap-2 text-[11px] text-zinc-400">
            <span className="h-2 w-2 rounded-full bg-emerald-400" />
            Resolved
          </span>
        </div>
      </div>

      <div className="mt-7 h-[260px] w-full">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ top: 5, right: 5, left: -22, bottom: 0 }}>
            <defs>
              <linearGradient id="createdGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#60a5fa" stopOpacity={0.22} />
                <stop offset="95%" stopColor="#60a5fa" stopOpacity={0} />
              </linearGradient>
              <linearGradient id="resolvedGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#34d399" stopOpacity={0.16} />
                <stop offset="95%" stopColor="#34d399" stopOpacity={0} />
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
              interval={1}
            />

            <YAxis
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
              activeDot={{ r: 4, fill: "#60a5fa", stroke: "#14151b", strokeWidth: 2 }}
            />

            <Area
              type="monotone"
              dataKey="resolved"
              name="Resolved"
              stroke="#34d399"
              strokeWidth={2}
              fill="url(#resolvedGradient)"
              activeDot={{ r: 4, fill: "#34d399", stroke: "#14151b", strokeWidth: 2 }}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </section>
  );
}
