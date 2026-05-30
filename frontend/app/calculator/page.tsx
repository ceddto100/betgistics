"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import type { MatchupRequest, ProjectionResponse } from "@/lib/types";
import { NumberField } from "@/components/NumberField";
import { ProjectionResult } from "@/components/ProjectionResult";

type Num = number | "";

// Flat form state keeps the JSX manageable; we assemble the nested request on
// submit. Empty strings become null so the engine falls back to league average.
interface FormState {
  home_team: string;
  away_team: string;
  sportsbook_total: Num;
  // offense [away, home]
  off: Record<"away" | "home", Record<string, Num>>;
  sp: Record<"away" | "home", Record<string, Num>>;
  bp: Record<"away" | "home", Record<string, Num>>;
  env: {
    park_factor: Num;
    temperature_f: Num;
    wind_speed_mph: Num;
    wind_direction: "out" | "in" | "cross" | "none";
    home_lineup_confirmed: boolean;
    away_lineup_confirmed: boolean;
    home_key_bats_out: Num;
    away_key_bats_out: Num;
  };
}

const emptyStats = (keys: string[]) => Object.fromEntries(keys.map((k) => [k, "" as Num]));

const OFF_KEYS = ["runs_per_game", "wrc_plus", "woba", "iso", "k_pct", "bb_pct"];
const SP_KEYS = ["era", "fip", "whip", "k_pct", "bb_pct", "hr_per_9"];
const BP_KEYS = ["era", "fip", "whip", "usage_last_3_days_ip"];

const initial: FormState = {
  home_team: "",
  away_team: "",
  sportsbook_total: "",
  off: { away: emptyStats(OFF_KEYS), home: emptyStats(OFF_KEYS) },
  sp: { away: emptyStats(SP_KEYS), home: emptyStats(SP_KEYS) },
  bp: { away: emptyStats(BP_KEYS), home: emptyStats(BP_KEYS) },
  env: {
    park_factor: "",
    temperature_f: "",
    wind_speed_mph: "",
    wind_direction: "none",
    home_lineup_confirmed: false,
    away_lineup_confirmed: false,
    home_key_bats_out: "",
    away_key_bats_out: "",
  },
};

// Sample matchup: hitter-friendly Coors-like setup, to demo an over lean.
const sample: FormState = {
  home_team: "Rockies",
  away_team: "Reds",
  sportsbook_total: 10.5,
  off: {
    away: { runs_per_game: 4.7, wrc_plus: 99, woba: 0.318, iso: 0.16, k_pct: 24, bb_pct: 8 },
    home: { runs_per_game: 4.9, wrc_plus: 102, woba: 0.325, iso: 0.17, k_pct: 23, bb_pct: 8 },
  },
  sp: {
    away: { era: 4.8, fip: 4.7, whip: 1.38, k_pct: 20, bb_pct: 8, hr_per_9: 1.4 },
    home: { era: 5.1, fip: 5.0, whip: 1.45, k_pct: 18, bb_pct: 9, hr_per_9: 1.6 },
  },
  bp: {
    away: { era: 4.3, fip: 4.2, whip: 1.3, usage_last_3_days_ip: 8 },
    home: { era: 4.6, fip: 4.5, whip: 1.4, usage_last_3_days_ip: 11 },
  },
  env: {
    park_factor: 112,
    temperature_f: 85,
    wind_speed_mph: 12,
    wind_direction: "out",
    home_lineup_confirmed: true,
    away_lineup_confirmed: true,
    home_key_bats_out: "",
    away_key_bats_out: "",
  },
};

const num = (v: Num): number | null => (v === "" ? null : Number(v));

const OFF_FIELDS: [string, string, string][] = [
  ["runs_per_game", "Runs/Game", "Average runs scored per game."],
  ["wrc_plus", "wRC+", "Park-adjusted offense. 100 = league average; >100 is above."],
  ["woba", "wOBA", "Weighted on-base average. League avg ~.320."],
  ["iso", "ISO", "Isolated power (extra-base ability). League avg ~.160."],
  ["k_pct", "K%", "Batter strikeout rate. Higher = fewer balls in play."],
  ["bb_pct", "BB%", "Batter walk rate. Higher = more baserunners."],
];
const SP_FIELDS: [string, string, string][] = [
  ["era", "ERA", "Earned runs allowed per 9. Lower is better."],
  ["fip", "FIP", "Fielding-independent pitching. More predictive than ERA."],
  ["whip", "WHIP", "Walks + hits per inning. Lower is better."],
  ["k_pct", "K%", "Pitcher strikeout rate. Higher is better."],
  ["bb_pct", "BB%", "Pitcher walk rate. Higher is worse."],
  ["hr_per_9", "HR/9", "Home runs allowed per 9 innings."],
];
const BP_FIELDS: [string, string, string][] = [
  ["era", "Bullpen ERA", "Relief ERA. Lower is better."],
  ["fip", "Bullpen FIP", "Relief fielding-independent pitching."],
  ["whip", "Bullpen WHIP", "Relief walks + hits per inning."],
  ["usage_last_3_days_ip", "Usage (3d IP)", "Relief innings over the last 3 days — fatigue proxy."],
];

export default function CalculatorPage() {
  const [form, setForm] = useState<FormState>(initial);
  const [result, setResult] = useState<ProjectionResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  function setStat(group: "off" | "sp" | "bp", side: "away" | "home", key: string, v: Num) {
    setForm((f) => ({ ...f, [group]: { ...f[group], [side]: { ...f[group][side], [key]: v } } }));
  }

  async function submit() {
    setError(null);
    if (!form.home_team || !form.away_team || form.sportsbook_total === "") {
      setError("Enter both teams and the sportsbook total to run a projection.");
      return;
    }
    const mapStats = (m: Record<string, Num>) =>
      Object.fromEntries(Object.entries(m).map(([k, v]) => [k, num(v)]));

    const payload: MatchupRequest = {
      home_team: form.home_team,
      away_team: form.away_team,
      sportsbook_total: Number(form.sportsbook_total),
      away_offense: mapStats(form.off.away),
      home_offense: mapStats(form.off.home),
      away_starter: mapStats(form.sp.away),
      home_starter: mapStats(form.sp.home),
      away_bullpen: mapStats(form.bp.away),
      home_bullpen: mapStats(form.bp.home),
      environment: {
        park_factor: num(form.env.park_factor),
        temperature_f: num(form.env.temperature_f),
        wind_speed_mph: num(form.env.wind_speed_mph),
        wind_direction: form.env.wind_direction,
        home_lineup_confirmed: form.env.home_lineup_confirmed,
        away_lineup_confirmed: form.env.away_lineup_confirmed,
        home_key_bats_out: num(form.env.home_key_bats_out) ?? 0,
        away_key_bats_out: num(form.env.away_key_bats_out) ?? 0,
      },
    };

    setLoading(true);
    try {
      setResult(await api.projectMlb(payload));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Projection failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-white">MLB Over/Under Calculator</h1>
          <p className="text-sm text-slate-400">
            Enter what you have — blank fields fall back to league average and lower the
            confidence score. Nothing here is a guaranteed pick.
          </p>
        </div>
        <div className="flex gap-2">
          <button className="btn-ghost" onClick={() => setForm(sample)}>
            Load sample
          </button>
          <button className="btn-ghost" onClick={() => { setForm(initial); setResult(null); }}>
            Reset
          </button>
        </div>
      </div>

      {/* Game basics */}
      <div className="card grid gap-4 sm:grid-cols-3">
        <label className="block">
          <span className="label">Away team</span>
          <input className="input" value={form.away_team}
            onChange={(e) => setForm((f) => ({ ...f, away_team: e.target.value }))} placeholder="Reds" />
        </label>
        <label className="block">
          <span className="label">Home team</span>
          <input className="input" value={form.home_team}
            onChange={(e) => setForm((f) => ({ ...f, home_team: e.target.value }))} placeholder="Rockies" />
        </label>
        <NumberField label="Sportsbook total" value={form.sportsbook_total} step={0.5}
          onChange={(v) => setForm((f) => ({ ...f, sportsbook_total: v }))} placeholder="8.5" />
      </div>

      {/* Per-side stat groups */}
      <div className="grid gap-6 lg:grid-cols-2">
        {(["away", "home"] as const).map((side) => (
          <div key={side} className="space-y-4">
            <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-300">
              {side === "away" ? "Away" : "Home"} — {(side === "away" ? form.away_team : form.home_team) || "team"}
            </h3>
            <div className="card">
              <div className="mb-2 text-xs font-semibold text-slate-400">Offense</div>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                {OFF_FIELDS.map(([key, label, hint]) => (
                  <NumberField key={key} label={label} hint={hint} value={form.off[side][key]}
                    onChange={(v) => setStat("off", side, key, v)} />
                ))}
              </div>
            </div>
            <div className="card">
              <div className="mb-2 text-xs font-semibold text-slate-400">Starting pitcher</div>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
                {SP_FIELDS.map(([key, label, hint]) => (
                  <NumberField key={key} label={label} hint={hint} value={form.sp[side][key]}
                    onChange={(v) => setStat("sp", side, key, v)} />
                ))}
              </div>
            </div>
            <div className="card">
              <div className="mb-2 text-xs font-semibold text-slate-400">Bullpen</div>
              <div className="grid grid-cols-2 gap-3">
                {BP_FIELDS.map(([key, label, hint]) => (
                  <NumberField key={key} label={label} hint={hint} value={form.bp[side][key]}
                    onChange={(v) => setStat("bp", side, key, v)} />
                ))}
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Environment */}
      <div className="card">
        <div className="mb-2 text-xs font-semibold text-slate-400">Game environment</div>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <NumberField label="Park factor" hint="100 = neutral; >100 favors hitters." step={1}
            value={form.env.park_factor} onChange={(v) => setForm((f) => ({ ...f, env: { ...f.env, park_factor: v } }))} />
          <NumberField label="Temp (°F)" hint="Warm air helps the ball carry." step={1}
            value={form.env.temperature_f} onChange={(v) => setForm((f) => ({ ...f, env: { ...f.env, temperature_f: v } }))} />
          <NumberField label="Wind (mph)" step={1}
            value={form.env.wind_speed_mph} onChange={(v) => setForm((f) => ({ ...f, env: { ...f.env, wind_speed_mph: v } }))} />
          <label className="block">
            <span className="label">Wind direction</span>
            <select className="input" value={form.env.wind_direction}
              onChange={(e) => setForm((f) => ({ ...f, env: { ...f.env, wind_direction: e.target.value as FormState["env"]["wind_direction"] } }))}>
              <option value="none">None / calm</option>
              <option value="out">Blowing out</option>
              <option value="in">Blowing in</option>
              <option value="cross">Crosswind</option>
            </select>
          </label>
          <NumberField label="Away bats out" hint="Key middle-order bats missing from the lineup." step={1}
            value={form.env.away_key_bats_out} onChange={(v) => setForm((f) => ({ ...f, env: { ...f.env, away_key_bats_out: v } }))} />
          <NumberField label="Home bats out" hint="Key middle-order bats missing from the lineup." step={1}
            value={form.env.home_key_bats_out} onChange={(v) => setForm((f) => ({ ...f, env: { ...f.env, home_key_bats_out: v } }))} />
          <label className="flex items-center gap-2 pt-6 text-sm text-slate-300">
            <input type="checkbox" checked={form.env.away_lineup_confirmed}
              onChange={(e) => setForm((f) => ({ ...f, env: { ...f.env, away_lineup_confirmed: e.target.checked } }))} />
            Away lineup confirmed
          </label>
          <label className="flex items-center gap-2 pt-6 text-sm text-slate-300">
            <input type="checkbox" checked={form.env.home_lineup_confirmed}
              onChange={(e) => setForm((f) => ({ ...f, env: { ...f.env, home_lineup_confirmed: e.target.checked } }))} />
            Home lineup confirmed
          </label>
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-under/40 bg-under/10 p-3 text-sm text-under">{error}</div>
      )}

      <div className="flex justify-center">
        <button className="btn-primary px-8" onClick={submit} disabled={loading}>
          {loading ? "Calculating…" : "Run projection"}
        </button>
      </div>

      {result && <ProjectionResult result={result} />}
    </div>
  );
}
