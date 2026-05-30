// Shared TypeScript types mirroring the backend API contract.

export type Lean = "over" | "under" | "no_bet";
export type EdgeStrength = "none" | "lean" | "strong" | "very_strong";
export type BetResult = "pending" | "win" | "loss" | "push";

export interface TeamOffenseIn {
  runs_per_game?: number | null;
  wrc_plus?: number | null;
  woba?: number | null;
  iso?: number | null;
  k_pct?: number | null;
  bb_pct?: number | null;
}

export interface StartingPitcherIn {
  era?: number | null;
  fip?: number | null;
  whip?: number | null;
  k_pct?: number | null;
  bb_pct?: number | null;
  hr_per_9?: number | null;
}

export interface BullpenIn {
  era?: number | null;
  fip?: number | null;
  whip?: number | null;
  usage_last_3_days_ip?: number | null;
}

export interface GameEnvironmentIn {
  park_factor?: number | null;
  temperature_f?: number | null;
  wind_speed_mph?: number | null;
  wind_direction?: "out" | "in" | "cross" | "none" | null;
  home_lineup_confirmed: boolean;
  away_lineup_confirmed: boolean;
  home_key_bats_out: number;
  away_key_bats_out: number;
}

export interface MatchupRequest {
  home_team: string;
  away_team: string;
  sportsbook_total: number;
  home_offense: TeamOffenseIn;
  away_offense: TeamOffenseIn;
  home_starter: StartingPitcherIn;
  away_starter: StartingPitcherIn;
  home_bullpen: BullpenIn;
  away_bullpen: BullpenIn;
  environment: GameEnvironmentIn;
}

export interface Factor {
  name: string;
  value: number;
  note: string;
}

export interface TeamProjection {
  team: string;
  projected_runs: number;
  factors: Factor[];
}

export interface Driver {
  label: string;
  impact: number;
  direction: string;
}

export interface ProjectionResponse {
  home_team: string;
  away_team: string;
  home_projection: TeamProjection;
  away_projection: TeamProjection;
  projected_total: number;
  sportsbook_total: number;
  edge: number;
  lean: Lean;
  edge_strength: EdgeStrength;
  confidence: number;
  drivers: Driver[];
  explanation: string;
}

export interface Bet {
  id: number;
  date: string;
  sport: string;
  teams: string;
  bet_type: string;
  pick: string;
  odds: number;
  stake: number;
  units: number | null;
  result: BetResult;
  profit_loss: number;
  units_won_lost: number;
  notes: string | null;
  projected_total: number | null;
  sportsbook_total: number | null;
}

export interface PerformanceBucket {
  name: string;
  bets: number;
  units: number;
  roi: number;
}

export interface PerformanceSummary {
  total_bets: number;
  settled_bets: number;
  wins: number;
  losses: number;
  pushes: number;
  pending: number;
  win_rate: number;
  total_staked: number;
  profit_loss: number;
  units_won_lost: number;
  roi: number;
  by_sport: PerformanceBucket[];
  by_bet_type: PerformanceBucket[];
}

export interface BankrollState {
  starting_bankroll: number;
  current_bankroll: number;
  unit_percent: number;
  max_daily_risk_percent: number;
  stop_loss_percent: number;
  profit_goal_percent: number;
}

export interface StakeRecommendation {
  unit_size: number;
  recommended_stake: number;
  units_risked: number;
  edge_strength: string;
  risk_level: string;
  daily_risk_remaining: number;
  warnings: string[];
}
