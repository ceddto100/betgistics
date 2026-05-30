"use client";

import { useState } from "react";
import type { ProjectionResponse } from "@/lib/types";
import { api } from "@/lib/api";
import { LeanBadge } from "./LeanBadge";

function EdgeMeter({ edge }: { edge: number }) {
  // Map edge in runs (-3..+3) to a 0..100 position on the meter.
  const clamped = Math.max(-3, Math.min(3, edge));
  const pct = ((clamped + 3) / 6) * 100;
  const color = edge > 0.5 ? "bg-over" : edge < -0.5 ? "bg-under" : "bg-nobet";
  return (
    <div>
      <div className="relative h-2 w-full rounded-full bg-ink-800">
        <div className="absolute left-1/2 top-1/2 h-3 w-px -translate-y-1/2 bg-slate-600" />
        <div
          className={`absolute top-1/2 h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full ${color} ring-2 ring-ink-950`}
          style={{ left: `${pct}%` }}
        />
      </div>
      <div className="mt-1 flex justify-between text-[10px] uppercase tracking-wide text-slate-500">
        <span>Under</span>
        <span>No bet</span>
        <span>Over</span>
      </div>
    </div>
  );
}

function TeamColumn({
  name,
  runs,
}: {
  name: string;
  runs: number;
}) {
  return (
    <div className="text-center">
      <div className="text-sm text-slate-400">{name}</div>
      <div className="text-3xl font-bold text-white">{runs.toFixed(1)}</div>
      <div className="text-[10px] uppercase tracking-wide text-slate-500">proj. runs</div>
    </div>
  );
}

export function ProjectionResult({ result }: { result: ProjectionResponse }) {
  const [aiAnswer, setAiAnswer] = useState<string | null>(null);
  const [aiSource, setAiSource] = useState<string>("");
  const [loadingAi, setLoadingAi] = useState(false);

  async function askAi() {
    setLoadingAi(true);
    try {
      const r = await api.explain(result);
      setAiAnswer(r.answer);
      setAiSource(r.source);
    } catch (e) {
      setAiAnswer(e instanceof Error ? e.message : "Could not reach the assistant.");
    } finally {
      setLoadingAi(false);
    }
  }

  return (
    <div className="card space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-lg font-semibold text-white">
          {result.away_team} @ {result.home_team}
        </h2>
        <LeanBadge lean={result.lean} strength={result.edge_strength} />
      </div>

      {/* Projected vs book */}
      <div className="grid grid-cols-3 items-center gap-3">
        <TeamColumn name={result.away_team} runs={result.away_projection.projected_runs} />
        <div className="text-center">
          <div className="text-4xl font-black text-white">{result.projected_total.toFixed(1)}</div>
          <div className="text-[10px] uppercase tracking-wide text-slate-500">model total</div>
          <div className="mt-1 text-xs text-slate-400">
            book {result.sportsbook_total.toFixed(1)} · edge{" "}
            <span className={result.edge > 0 ? "text-over" : result.edge < 0 ? "text-under" : "text-slate-300"}>
              {result.edge > 0 ? "+" : ""}
              {result.edge.toFixed(1)}
            </span>
          </div>
        </div>
        <TeamColumn name={result.home_team} runs={result.home_projection.projected_runs} />
      </div>

      <EdgeMeter edge={result.edge} />

      {/* Confidence */}
      <div className="flex items-center gap-3 text-xs text-slate-400">
        <span>Data confidence</span>
        <div className="h-1.5 flex-1 rounded-full bg-ink-800">
          <div
            className="h-1.5 rounded-full bg-brand"
            style={{ width: `${Math.round(result.confidence * 100)}%` }}
          />
        </div>
        <span>{Math.round(result.confidence * 100)}%</span>
      </div>

      {/* Explanation */}
      <p className="rounded-lg bg-ink-800/60 p-3 text-sm leading-relaxed text-slate-200">
        {result.explanation}
      </p>

      {/* Drivers */}
      {result.drivers.length > 0 && (
        <div>
          <div className="label">Main stat drivers</div>
          <ul className="space-y-1">
            {result.drivers.map((d, i) => (
              <li key={i} className="flex items-start gap-2 text-sm text-slate-300">
                <span
                  className={`mt-0.5 stat-pill ${
                    d.direction === "over" ? "bg-over/15 text-over" : "bg-under/15 text-under"
                  }`}
                >
                  {d.impact > 0 ? "+" : ""}
                  {d.impact.toFixed(2)}
                </span>
                <span>{d.label}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* AI assistant */}
      <div className="border-t border-ink-800 pt-4">
        <button className="btn-ghost" onClick={askAi} disabled={loadingAi}>
          {loadingAi ? "Thinking…" : "Explain with AI assistant"}
        </button>
        {aiAnswer && (
          <div className="mt-3 rounded-lg border border-brand/30 bg-brand/5 p-3 text-sm text-slate-200">
            <div className="mb-1 text-[10px] uppercase tracking-wide text-slate-500">
              Assistant ({aiSource === "llm" ? "AI" : "rule-based"}) — explains the formula, does not predict
            </div>
            {aiAnswer}
          </div>
        )}
      </div>
    </div>
  );
}
