// Thin typed client for the Betgistics FastAPI backend.

import type {
  Bet,
  BankrollState,
  MatchupRequest,
  PerformanceSummary,
  ProjectionResponse,
  StakeRecommendation,
} from "./types";

const BASE_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    cache: "no-store",
    ...init,
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const api = {
  projectMlb: (payload: MatchupRequest) =>
    request<ProjectionResponse>("/api/projections/mlb", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  explain: (projection: ProjectionResponse, question?: string) =>
    request<{ answer: string; source: string }>("/api/projections/explain", {
      method: "POST",
      body: JSON.stringify({ projection, question }),
    }),

  listBets: () => request<Bet[]>("/api/bets"),
  createBet: (payload: Partial<Bet>) =>
    request<Bet>("/api/bets", { method: "POST", body: JSON.stringify(payload) }),
  updateBet: (id: number, payload: { result?: string; notes?: string }) =>
    request<Bet>(`/api/bets/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  deleteBet: (id: number) => request<void>(`/api/bets/${id}`, { method: "DELETE" }),
  performance: () => request<PerformanceSummary>("/api/bets/performance"),

  getBankroll: () => request<BankrollState>("/api/bankroll"),
  updateBankroll: (payload: Partial<BankrollState>) =>
    request<BankrollState>("/api/bankroll", { method: "PUT", body: JSON.stringify(payload) }),
  recommendStake: (edgeStrength: string, confidence: number) =>
    request<StakeRecommendation>(
      `/api/bankroll/recommend?edge_strength=${edgeStrength}&confidence=${confidence}`,
    ),
};
