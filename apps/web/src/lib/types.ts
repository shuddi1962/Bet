// Football Intelligence Engine - Core Library
// Pure TypeScript, no Python startup delay.

export type DataQuality = "A_PLUS" | "A" | "B" | "C" | "D" | "INSUFFICIENT";
export type Confidence = "HIGH" | "MEDIUM" | "LOW";
export type Status = "QUALIFIED_VALUE" | "MONITOR" | "PASS";
export type TaskType = "fast_analysis" | "deep_reasoning" | "research_summary" | "explanation";

export interface Fixture {
  id: string;
  home_team: string;
  away_team: string;
  competition: string;
  country: string;
  kickoff: string;
  venue: string | null;
  status: string;
  source: string;
  home_form: string;
  away_form: string;
  home_goals_scored_avg: number;
  home_goals_conceded_avg: number;
  away_goals_scored_avg: number;
  away_goals_conceded_avg: number;
  elo_home: number;
  elo_away: number;
  h2h_home_win_pct: number;
  h2h_draw_pct: number;
  h2h_away_win_pct: number;
  btts_pct: number;
  over25_pct: number;
  rest_days_home: number;
  rest_days_away: number;
  home_advantage: number;
}

export interface MarketOdds {
  home_win: number;
  draw: number;
  away_win: number;
  over_25: number;
  under_25: number;
  btts_yes: number;
  btts_no: number;
  retrieved_at: string;
}

export interface ModelContribution {
  model: string;
  probability: number;
}

export interface PredictionResult {
  fixture_id: string;
  home_team: string;
  away_team: string;
  competition: string;
  market: string;
  selection: string;
  raw_probability: number;
  calibrated_probability: number;
  fair_odds: number;
  confidence: Confidence;
  data_quality: DataQuality;
  status: Status;
  model_agreement: number;
  models: Record<string, number>;
  reasoning: string[];
  risks: string[];
  snapshot_time: string;
  market_odds: number | null;
  edge: number | null;
  ev: number | null;
  kelly_fraction: number | null;
  ai_explanation: string | null;
}

export interface DailySummary {
  date: string;
  run_started_at: string;
  run_completed_at: string | null;
  duration_seconds: number;
  fixtures: { total: number; confirmed: number; unresolved: number; insufficient: number };
  predictions: { total: number; high_confidence: number; value: number; pass: number };
  longbets: Record<string, LongBetSlip[]>;
  top_signals: TopSignal[];
  data_quality: Record<string, number>;
  sources: { succeeded: string[]; failed: string[] };
  errors: string[];
  warnings: string[];
  recommendations: string[];
  ai_summary: string | null;
}

export interface TopSignal {
  fixture_id: string;
  match: string;
  competition: string;
  market: string;
  selection: string;
  probability: number;
  fair_odds: number;
  market_odds: number | null;
  edge: number;
  ev: number;
  confidence: Confidence;
  data_quality: DataQuality;
  model_agreement: number;
}

export interface LongBetSlip {
  slip_id: string;
  slip_type: string;
  n_selections: number;
  joint_probability: number;
  combined_odds: number;
  expected_value: number;
  risk: "LOW" | "MEDIUM" | "HIGH";
  warnings: string[];
  created_at: string;
  selections: Array<{
    fixture_id: string;
    match: string;
    market: string;
    selection: string;
    probability: number;
    odds: number;
  }>;
}
