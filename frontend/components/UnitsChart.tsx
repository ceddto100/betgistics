"use client";

import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { Bet } from "@/lib/types";

// Cumulative units won/lost over settled bets (oldest -> newest), so the user
// can see their long-term trend at a glance.
export function UnitsChart({ bets }: { bets: Bet[] }) {
  const settled = bets
    .filter((b) => b.result !== "pending")
    .slice()
    .sort((a, b) => new Date(a.date).getTime() - new Date(b.date).getTime());

  if (settled.length === 0) return null;

  let running = 0;
  const data = settled.map((b, i) => {
    running += b.units_won_lost;
    return { idx: i + 1, units: Number(running.toFixed(2)) };
  });

  const positive = running >= 0;
  const stroke = positive ? "#16a34a" : "#dc2626";

  return (
    <div className="card">
      <div className="label">Cumulative units (settled bets)</div>
      <div className="h-48 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ top: 10, right: 8, left: -20, bottom: 0 }}>
            <defs>
              <linearGradient id="units" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={stroke} stopOpacity={0.4} />
                <stop offset="100%" stopColor={stroke} stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
            <XAxis dataKey="idx" stroke="#64748b" fontSize={11} tickLine={false} />
            <YAxis stroke="#64748b" fontSize={11} tickLine={false} />
            <Tooltip
              contentStyle={{ background: "#1e293b", border: "1px solid #334155", borderRadius: 8, fontSize: 12 }}
              labelFormatter={(v) => `Bet #${v}`}
              formatter={(v: number) => [`${v} u`, "Cumulative"]}
            />
            <Area type="monotone" dataKey="units" stroke={stroke} strokeWidth={2} fill="url(#units)" />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
