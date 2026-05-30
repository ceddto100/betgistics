"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import type { BankrollState, PerformanceSummary } from "@/lib/types";

function Stat({ label, value, tone }: { label: string; value: string; tone?: "up" | "down" }) {
  return (
    <div className="card">
      <div className="label">{label}</div>
      <div
        className={`text-2xl font-bold ${
          tone === "up" ? "text-over" : tone === "down" ? "text-under" : "text-white"
        }`}
      >
        {value}
      </div>
    </div>
  );
}

export default function Dashboard() {
  const [perf, setPerf] = useState<PerformanceSummary | null>(null);
  const [bank, setBank] = useState<BankrollState | null>(null);
  const [offline, setOffline] = useState(false);

  useEffect(() => {
    Promise.all([api.performance(), api.getBankroll()])
      .then(([p, b]) => {
        setPerf(p);
        setBank(b);
      })
      .catch(() => setOffline(true));
  }, []);

  const tone = (n: number) => (n > 0 ? "up" : n < 0 ? "down" : undefined);

  return (
    <div className="space-y-8">
      <section className="rounded-2xl border border-ink-700/60 bg-gradient-to-br from-ink-900 to-ink-950 p-8">
        <h1 className="text-3xl font-bold text-white">Stop guessing. Start calculating.</h1>
        <p className="mt-2 max-w-2xl text-slate-300">
          Betgistics runs your matchup data through a transparent, weighted projection
          formula, compares it to the sportsbook line, and tells you whether the numbers
          show an over lean, under lean, or no bet — and exactly why.
        </p>
        <div className="mt-5 flex flex-wrap gap-3">
          <Link href="/calculator" className="btn-primary">
            Run an MLB projection
          </Link>
          <Link href="/tracker" className="btn-ghost">
            Track a bet
          </Link>
        </div>
      </section>

      {offline ? (
        <div className="card text-sm text-slate-400">
          Backend not reachable. Start the API (<code className="text-slate-300">uvicorn app.main:app</code>{" "}
          in <code className="text-slate-300">/backend</code>) to see live performance and bankroll data.
        </div>
      ) : (
        <>
          <section>
            <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-400">
              Performance
            </h2>
            <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
              <Stat label="Record (W-L-P)" value={perf ? `${perf.wins}-${perf.losses}-${perf.pushes}` : "—"} />
              <Stat label="Win rate" value={perf ? `${perf.win_rate}%` : "—"} />
              <Stat label="Units" value={perf ? perf.units_won_lost.toFixed(2) : "—"} tone={perf ? tone(perf.units_won_lost) : undefined} />
              <Stat label="ROI" value={perf ? `${perf.roi}%` : "—"} tone={perf ? tone(perf.roi) : undefined} />
            </div>
          </section>

          <section>
            <h2 className="mb-3 text-sm font-semibold uppercase tracking-wide text-slate-400">
              Bankroll
            </h2>
            <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
              <Stat label="Current" value={bank ? `$${bank.current_bankroll.toFixed(2)}` : "—"} />
              <Stat label="Starting" value={bank ? `$${bank.starting_bankroll.toFixed(2)}` : "—"} />
              <Stat label="Unit size" value={bank ? `${bank.unit_percent}%` : "—"} />
              <Stat label="P/L" value={perf ? `$${perf.profit_loss.toFixed(2)}` : "—"} tone={perf ? tone(perf.profit_loss) : undefined} />
            </div>
          </section>
        </>
      )}

      <section className="grid gap-4 md:grid-cols-3">
        {[
          ["1. The Stats Layer", "Enter team offense, starting pitching, bullpen, park and weather. Missing data falls back to league average."],
          ["2. The Formula Layer", "A weighted, clamped model projects each team's runs and the game total — no black box, every factor is shown."],
          ["3. The AI Assistant", "Explains the projection in plain language. It never predicts or guarantees — the math makes the call."],
        ].map(([title, body]) => (
          <div key={title} className="card">
            <div className="font-semibold text-white">{title}</div>
            <p className="mt-1 text-sm text-slate-400">{body}</p>
          </div>
        ))}
      </section>
    </div>
  );
}
