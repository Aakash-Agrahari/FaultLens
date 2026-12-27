import { ArrowLeft, Construction } from "lucide-react";
import { useNavigate } from "react-router-dom";

interface PlaceholderPageProps {
  title: string;
  description: string;
}

export default function PlaceholderPage({
  title,
  description,
}: PlaceholderPageProps) {
  const navigate = useNavigate();

  return (
    <div className="mx-auto flex min-h-[65vh] max-w-4xl flex-col items-center justify-center px-6 text-center">
      <div className="mb-5 flex h-14 w-14 items-center justify-center rounded-2xl border border-blue-400/15 bg-blue-400/10 text-blue-300">
        <Construction size={25} />
      </div>

      <p className="mb-2 text-[11px] font-semibold tracking-[0.18em] text-blue-400">
        FAULTLENS WORKSPACE
      </p>
      <h1 className="text-2xl font-semibold tracking-tight text-white">
        {title}
      </h1>
      <p className="mt-3 max-w-md text-sm leading-6 text-zinc-500">
        {description}
      </p>

      <button
        onClick={() => navigate("/")}
        className="mt-7 flex items-center gap-2 rounded-lg border border-white/10 px-4 py-2.5 text-xs font-medium text-zinc-300 transition hover:bg-white/[0.06] hover:text-white"
      >
        <ArrowLeft size={14} />
        Back to overview
      </button>
    </div>
  );
}
