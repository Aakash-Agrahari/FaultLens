export default function Overview() {
  return (
    <div className="mx-auto max-w-[1600px] p-6 md:p-8">
      <p className="text-sm text-zinc-500">Welcome back</p>
      <h1 className="mt-1 text-2xl font-semibold tracking-tight text-white">
        Overview
      </h1>
      <p className="mt-2 text-sm text-zinc-500">
        Your incident intelligence workspace.
      </p>

      <div className="mt-8 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {["Total incidents", "Active incidents", "Investigations", "Resolved"].map(
          (label) => (
            <div
              key={label}
              className="rounded-xl border border-white/[0.07] bg-[#14151b] p-5"
            >
              <p className="text-sm text-zinc-500">{label}</p>
              <p className="mt-3 text-3xl font-semibold text-white">—</p>
              <p className="mt-2 text-xs text-zinc-600">
                Waiting for backend integration
              </p>
            </div>
          )
        )}
      </div>
    </div>
  );
}
