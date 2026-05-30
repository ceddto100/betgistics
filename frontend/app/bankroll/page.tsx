"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { BankrollState, PerformanceSummary, StakeRecommendation } from "@/lib/types";

export default function BankrollPage() {
  const [bank, setBank] = useState<BankrollState | null>(null);
  const [perf, setPerf] = useState<PerformanceSummary | null>(null);
  const [rec, setRec] = useState<StakeRecommendation | null>(null);
  const [edge, setEdge] = useState("lean");
  const [confidence, setConfidence] = useState(0.85);
  const [saved, setSaved] = useState(false);

  async function refresh() {
    const [b, p] = await Promise.all([api.getBankroll(), api.performance()]);
    setBank(b);
    setPerf(p);
  }

  useEffect(() => {
    refresh().catch(() => undefined);
  }, []);

  async function save() {
    if (!bank) return;
    const updated = await api.updateBankroll(bank);
    setBank(updated);
    setSaved(true);
    setTimeout(() => setSaved(false), 1500);
  }

  async function getRec() {
    setRec(await api.recommendStake(edge, confidence));
  }

  if (!bank) {
    return <div className="card text-sm text-slate-400">Loading bankroll… is the backend running?</div>;
  }

  const profit = bank.current_bankroll - bank.starting_bankroll;
  const profitPct = (profit / bank.starting_bankroll) * 100;
  const hitStopLoss = profitPct <= -bank.stop_loss_percent;
  const hitGoal = profitPct >= bank.profit_goal_percent;

  const set = (k: keyof BankrollState, v: number) => setBank({ ...bank, [k]: v });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Bankroll Management</h1>
        <p className="text-sm text-slate-400">
          Protect your money first. Set your unit size and limits, then let Betgistics size
          bets responsibly — even strong projections lose.
        </p>
      </div>

      {/* Status banners */}
      {hitStopLoss && (
        <div className="rounded-lg border border-under/40 bg-under/10 p-3 text-sm text-under">
          You have hit your stop-loss limit ({bank.stop_loss_percent}%). The disciplined move is
          to stop betting and reset. Do not chase losses.
        </div>
      )}
      {hitGoal && (
        <div className="rounded-lg border border-over/40 bg-over/10 p-3 text-sm text-over">
          You have reached your profit goal ({bank.profit_goal_percent}%). Consider banking the win.
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-3">
        <div className="card">
          <div className="label">Current bankroll</div>
          <div className="text-2xl font-bold text-white">${bank.current_bankroll.toFixed(2)}</div>
          <div className={`text-sm ${profit >= 0 ? "text-over" : "text-under"}`}>
            {profit >= 0 ? "+" : ""}${profit.toFixed(2)} ({profitPct.toFixed(1)}%)
          </div>
        </div>
        <div className="card">
          <div className="label">1 unit</div>
          <div className="text-2xl font-bold text-white">
            ${((bank.current_bankroll * bank.unit_percent) / 100).toFixed(2)}
          </div>
          <div className="text-sm text-slate-400">{bank.unit_percent}% of bankroll</div>
        </div>
        <div className="card">
          <div className="label">Settled record</div>
          <div className="text-2xl font-bold text-white">
            {perf ? `${perf.wins}-${perf.losses}-${perf.pushes}` : "—"}
          </div>
          <div className="text-sm text-slate-400">{perf ? `${perf.roi}% ROI` : ""}</div>
        </div>
      </div>

      {/* Settings */}
      <div className="card">
        <div className="mb-3 text-sm font-semibold text-white">Settings</div>
        <div className="grid grid-cols-2 gap-4 md:grid-cols-3">
          {([
            ["starting_bankroll", "Starting bankroll ($)", 1],
            ["current_bankroll", "Current bankroll ($)", 1],
            ["unit_percent", "Unit size (% of bankroll)", 0.25],
            ["max_daily_risk_percent", "Max daily risk (%)", 0.5],
            ["stop_loss_percent", "Stop-loss (%)", 1],
            ["profit_goal_percent", "Profit goal (%)", 1],
          ] as [keyof BankrollState, string, number][]).map(([key, label, step]) => (
            <label key={key}>
              <span className="label">{label}</span>
              <input className="input" type="number" step={step} value={bank[key]}
                onChange={(e) => set(key, Number(e.target.value))} />
            </label>
          ))}
        </div>
        <div className="mt-4 flex items-center gap-3">
          <button className="btn-primary" onClick={save}>Save settings</button>
          {saved && <span className="text-sm text-over">Saved ✓</span>}
        </div>
      </div>

      {/* Stake recommender */}
      <div className="card">
        <div className="mb-3 text-sm font-semibold text-white">Stake recommender</div>
        <p className="mb-3 text-sm text-slate-400">
          Plug in the model&apos;s edge strength and confidence to get a responsible stake,
          capped by your daily risk limit.
        </p>
        <div className="grid gap-4 sm:grid-cols-3">
          <label>
            <span className="label">Edge strength</span>
            <select className="input" value={edge} onChange={(e) => setEdge(e.target.value)}>
              <option value="none">No bet</option>
              <option value="lean">Lean</option>
              <option value="strong">Strong</option>
              <option value="very_strong">Very strong</option>
            </select>
          </label>
          <label>
            <span className="label">Confidence ({Math.round(confidence * 100)}%)</span>
            <input type="range" min={0} max={1} step={0.05} value={confidence}
              onChange={(e) => setConfidence(Number(e.target.value))} className="w-full pt-3" />
          </label>
          <div className="flex items-end">
            <button className="btn-primary w-full" onClick={getRec}>Recommend stake</button>
          </div>
        </div>

        {rec && (
          <div className="mt-4 rounded-lg bg-ink-800/60 p-4">
            <div className="flex flex-wrap items-baseline gap-x-6 gap-y-2">
              <div>
                <div className="label">Recommended stake</div>
                <div className="text-2xl font-bold text-white">${rec.recommended_stake.toFixed(2)}</div>
              </div>
              <div>
                <div className="label">Units</div>
                <div className="text-lg font-semibold text-slate-200">{rec.units_risked}</div>
              </div>
              <div>
                <div className="label">Risk level</div>
                <div className="text-lg font-semibold text-slate-200">{rec.risk_level}</div>
              </div>
              <div>
                <div className="label">Daily risk left</div>
                <div className="text-lg font-semibold text-slate-200">${rec.daily_risk_remaining.toFixed(2)}</div>
              </div>
            </div>
            {rec.warnings.length > 0 && (
              <ul className="mt-3 space-y-1 text-sm text-amber-300/90">
                {rec.warnings.map((w, i) => (
                  <li key={i}>⚠ {w}</li>
                ))}
              </ul>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
