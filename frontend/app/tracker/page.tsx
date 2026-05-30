"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Bet, BetResult, PerformanceSummary } from "@/lib/types";
import { UnitsChart } from "@/components/UnitsChart";

const RESULT_STYLES: Record<BetResult, string> = {
  pending: "bg-nobet/15 text-slate-300",
  win: "bg-over/15 text-over",
  loss: "bg-under/15 text-under",
  push: "bg-slate-500/15 text-slate-300",
};

const emptyForm = {
  teams: "",
  bet_type: "over",
  pick: "",
  odds: -110,
  stake: 50,
  units: 1,
  notes: "",
};

export default function TrackerPage() {
  const [bets, setBets] = useState<Bet[]>([]);
  const [perf, setPerf] = useState<PerformanceSummary | null>(null);
  const [form, setForm] = useState({ ...emptyForm });
  const [error, setError] = useState<string | null>(null);

  async function refresh() {
    try {
      const [b, p] = await Promise.all([api.listBets(), api.performance()]);
      setBets(b);
      setPerf(p);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load bets.");
    }
  }

  useEffect(() => {
    refresh();
  }, []);

  async function addBet() {
    setError(null);
    if (!form.teams || !form.pick) {
      setError("Enter the teams and your pick.");
      return;
    }
    try {
      await api.createBet({
        teams: form.teams,
        bet_type: form.bet_type,
        pick: form.pick,
        odds: Number(form.odds),
        stake: Number(form.stake),
        units: Number(form.units),
        notes: form.notes || undefined,
      } as Partial<Bet>);
      setForm({ ...emptyForm });
      refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not save bet.");
    }
  }

  async function settle(id: number, result: BetResult) {
    await api.updateBet(id, { result });
    refresh();
  }

  async function remove(id: number) {
    await api.deleteBet(id);
    refresh();
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white">Bet Tracker</h1>
        <p className="text-sm text-slate-400">
          A bettor cannot improve what they do not track. Log every bet and let the numbers
          show where you actually have an edge.
        </p>
      </div>

      {perf && (
        <div className="grid grid-cols-2 gap-4 md:grid-cols-5">
          {[
            ["Record", `${perf.wins}-${perf.losses}-${perf.pushes}`],
            ["Win rate", `${perf.win_rate}%`],
            ["Units", perf.units_won_lost.toFixed(2)],
            ["P/L", `$${perf.profit_loss.toFixed(2)}`],
            ["ROI", `${perf.roi}%`],
          ].map(([l, v]) => (
            <div key={l} className="card">
              <div className="label">{l}</div>
              <div className="text-xl font-bold text-white">{v}</div>
            </div>
          ))}
        </div>
      )}

      {/* Add bet form */}
      <div className="card grid gap-3 md:grid-cols-6">
        <label className="md:col-span-2">
          <span className="label">Teams</span>
          <input className="input" placeholder="Reds @ Rockies" value={form.teams}
            onChange={(e) => setForm({ ...form, teams: e.target.value })} />
        </label>
        <label>
          <span className="label">Bet type</span>
          <select className="input" value={form.bet_type} onChange={(e) => setForm({ ...form, bet_type: e.target.value })}>
            {["over", "under", "spread", "moneyline", "prop", "parlay", "team total"].map((t) => (
              <option key={t} value={t}>{t}</option>
            ))}
          </select>
        </label>
        <label>
          <span className="label">Pick</span>
          <input className="input" placeholder="Over 10.5" value={form.pick}
            onChange={(e) => setForm({ ...form, pick: e.target.value })} />
        </label>
        <label>
          <span className="label">Odds</span>
          <input className="input" type="number" value={form.odds}
            onChange={(e) => setForm({ ...form, odds: Number(e.target.value) })} />
        </label>
        <label>
          <span className="label">Stake ($)</span>
          <input className="input" type="number" value={form.stake}
            onChange={(e) => setForm({ ...form, stake: Number(e.target.value) })} />
        </label>
        <label>
          <span className="label">Units</span>
          <input className="input" type="number" step="0.5" value={form.units}
            onChange={(e) => setForm({ ...form, units: Number(e.target.value) })} />
        </label>
        <label className="md:col-span-4">
          <span className="label">Notes</span>
          <input className="input" placeholder="Model leaned over +1.2, bullpen fatigue"
            value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} />
        </label>
        <div className="flex items-end md:col-span-1">
          <button className="btn-primary w-full" onClick={addBet}>Log bet</button>
        </div>
      </div>

      {error && <div className="rounded-lg border border-under/40 bg-under/10 p-3 text-sm text-under">{error}</div>}

      <UnitsChart bets={bets} />

      {/* Bets table */}
      <div className="card overflow-x-auto p-0">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-ink-700 text-xs uppercase tracking-wide text-slate-500">
            <tr>
              {["Date", "Teams", "Pick", "Odds", "Stake", "Result", "P/L", "Units", ""].map((h) => (
                <th key={h} className="px-4 py-3 font-medium">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {bets.length === 0 && (
              <tr><td colSpan={9} className="px-4 py-8 text-center text-slate-500">No bets logged yet.</td></tr>
            )}
            {bets.map((b) => (
              <tr key={b.id} className="border-b border-ink-800/60">
                <td className="px-4 py-3 text-slate-400">{new Date(b.date).toLocaleDateString()}</td>
                <td className="px-4 py-3 text-slate-200">{b.teams}</td>
                <td className="px-4 py-3">
                  <span className="text-slate-200">{b.pick}</span>
                  <span className="ml-2 text-xs text-slate-500">{b.bet_type}</span>
                </td>
                <td className="px-4 py-3 text-slate-300">{b.odds > 0 ? `+${b.odds}` : b.odds}</td>
                <td className="px-4 py-3 text-slate-300">${b.stake.toFixed(0)}</td>
                <td className="px-4 py-3">
                  {b.result === "pending" ? (
                    <div className="flex gap-1">
                      {(["win", "loss", "push"] as BetResult[]).map((r) => (
                        <button key={r} onClick={() => settle(b.id, r)}
                          className={`stat-pill ${RESULT_STYLES[r]} hover:opacity-80`}>{r}</button>
                      ))}
                    </div>
                  ) : (
                    <span className={`stat-pill ${RESULT_STYLES[b.result]}`}>{b.result}</span>
                  )}
                </td>
                <td className={`px-4 py-3 font-medium ${b.profit_loss > 0 ? "text-over" : b.profit_loss < 0 ? "text-under" : "text-slate-300"}`}>
                  {b.profit_loss > 0 ? "+" : ""}{b.profit_loss.toFixed(2)}
                </td>
                <td className="px-4 py-3 text-slate-300">{b.units_won_lost.toFixed(2)}</td>
                <td className="px-4 py-3">
                  <button onClick={() => remove(b.id)} className="text-xs text-slate-500 hover:text-under">✕</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Best/worst breakdown */}
      {perf && perf.by_bet_type.length > 0 && (
        <div className="grid gap-4 md:grid-cols-2">
          <div className="card">
            <div className="label">Performance by bet type</div>
            <ul className="mt-2 space-y-1 text-sm">
              {perf.by_bet_type.map((b) => (
                <li key={b.name} className="flex justify-between">
                  <span className="text-slate-300">{b.name} <span className="text-slate-500">({b.bets})</span></span>
                  <span className={b.units > 0 ? "text-over" : b.units < 0 ? "text-under" : "text-slate-300"}>
                    {b.units > 0 ? "+" : ""}{b.units.toFixed(2)}u · {b.roi}% ROI
                  </span>
                </li>
              ))}
            </ul>
          </div>
          <div className="card">
            <div className="label">Performance by sport</div>
            <ul className="mt-2 space-y-1 text-sm">
              {perf.by_sport.map((b) => (
                <li key={b.name} className="flex justify-between">
                  <span className="text-slate-300">{b.name} <span className="text-slate-500">({b.bets})</span></span>
                  <span className={b.units > 0 ? "text-over" : b.units < 0 ? "text-under" : "text-slate-300"}>
                    {b.units > 0 ? "+" : ""}{b.units.toFixed(2)}u · {b.roi}% ROI
                  </span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </div>
  );
}
