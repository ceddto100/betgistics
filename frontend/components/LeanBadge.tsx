import type { EdgeStrength, Lean } from "@/lib/types";

const LEAN_STYLES: Record<Lean, string> = {
  over: "bg-over/15 text-over border border-over/30",
  under: "bg-under/15 text-under border border-under/30",
  no_bet: "bg-nobet/15 text-slate-300 border border-nobet/30",
};

const LEAN_LABEL: Record<Lean, string> = {
  over: "Over Lean",
  under: "Under Lean",
  no_bet: "No Bet",
};

const STRENGTH_LABEL: Record<EdgeStrength, string> = {
  none: "Edge too small",
  lean: "Modest edge",
  strong: "Strong edge",
  very_strong: "Very strong edge",
};

export function LeanBadge({ lean, strength }: { lean: Lean; strength: EdgeStrength }) {
  return (
    <div className="flex items-center gap-2">
      <span className={`stat-pill ${LEAN_STYLES[lean]}`}>{LEAN_LABEL[lean]}</span>
      <span className="text-xs text-slate-400">{STRENGTH_LABEL[strength]}</span>
    </div>
  );
}
