import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";

const data = [
  { name: "Critical", value: 8, color: "#f87171" },
  { name: "High", value: 16, color: "#fb923c" },
  { name: "Medium", value: 23, color: "#fbbf24" },
  { name: "Low", value: 11, color: "#60a5fa" },
];

function SeverityTooltip({
  active,
  payload,
}: {
  active?: boolean;
  payload?: Array<{ name: string; value: number; payload: { color: string } }>;
}) {
  if (!active || !payload?.length) return null;

  const item = payload[0];

  return (
    <div className="rounded-lg border border-white/10 bg-[#1b1c24] px-3 py-2 shadow-xl">
      <p className="text-xs text-zinc-300">{item.name}</p>
      <p className="mt-1 text-sm font-semibold text-white">
        {item.value} incidents
      </p>
    </div>
  );
}

export default function SeverityChart() {
  const total = data.reduce((sum, item) => sum + item.value, 0);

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
          <span className="mt-1 text-[10px] text-zinc-500">Total incidents</span>
        </div>
      </div>

      <div className="mt-3 grid grid-cols-2 gap-x-4 gap-y-3">
        {data.map((item) => (
          <div key={item.name} className="flex items-center justify-between gap-2">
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
