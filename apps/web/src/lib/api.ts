// Frontend API client - uses standalone Node.js API server
const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:3002";

async function fetchAPI<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${endpoint}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  
  if (!response.ok) {
    throw new Error(`API error: ${response.status}`);
  }
  
  return response.json();
}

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
  confidence: "HIGH" | "MEDIUM" | "LOW";
  data_quality: "A_PLUS" | "A" | "B" | "C" | "D" | "INSUFFICIENT";
  status: "QUALIFIED_VALUE" | "MONITOR" | "PASS";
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
  confidence: "HIGH" | "MEDIUM" | "LOW";
  data_quality: "A_PLUS" | "A" | "B" | "C" | "D" | "INSUFFICIENT";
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

export interface AIHealth {
  configured: boolean;
  total_candidates: number;
  enabled_candidates: number;
  session_stats: Record<string, unknown>;
  models: Array<{
    id: string; tier: string; speed: string; strength: string;
    requests: number; errors: number; consec_failures: number;
    avg_latency_ms: number; last_success: string | null;
  }>;
}

export interface HealthResponse {
  status: string;
  version: string;
  timestamp: string;
  ai_gateway: {
    configured: boolean;
    total_candidates: number;
    session_stats: Record<string, unknown>;
  };
  data_sources: Record<string, boolean>;
  models_loaded: boolean;
  predictions_in_cache: number;
  fixtures_in_cache: number;
}

export const pipelineApi = {
  runDaily: async (targetDate: string): Promise<DailySummary> => {
    return fetchAPI<DailySummary>("/pipeline/daily", {
      method: "POST",
      body: JSON.stringify({ target_date: targetDate }),
    });
  },
  getDaily: async (targetDate: string): Promise<DailySummary> => {
    return fetchAPI<DailySummary>(`/pipeline/daily?target_date=${targetDate}`);
  },
};

export const fixturesApi = {
  getAll: async (targetDate?: string): Promise<{ count: number; fixtures: Fixture[]; leagues: string[] }> => {
    const params = targetDate ? `?target_date=${targetDate}` : "";
    return fetchAPI<{ count: number; fixtures: Fixture[]; leagues: string[] }>(`/fixtures${params}`);
  },
  getById: async (fixtureId: string): Promise<Fixture> => {
    return fetchAPI<Fixture>(`/fixtures/${fixtureId}`);
  },
  getByDate: async (dateStr: string): Promise<{ count: number; leagues: string[]; fixtures: Fixture[] }> => {
    return fetchAPI<{ count: number; leagues: string[]; fixtures: Fixture[] }>(`/fixtures/date/${dateStr}`);
  },
};

export const predictionsApi = {
  generate: async (
    fixture: Partial<Fixture>,
    markets: string[]
  ): Promise<{ predictions: PredictionResult[] }> => {
    return fetchAPI<{ predictions: PredictionResult[] }>("/predictions", {
      method: "POST",
      body: JSON.stringify({ fixture, markets }),
    });
  },
  getTop: async (params: {
    min_prob?: number;
    min_ev?: number;
    market?: string;
    competition?: string;
    limit?: number;
  } = {}): Promise<{ predictions: PredictionResult[]; count: number }> => {
    const searchParams = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined) searchParams.append(k, String(v));
    });
    return fetchAPI<{ predictions: PredictionResult[]; count: number }>(`/predictions?${searchParams}`);
  },
};

export const valueApi = {
  getOpportunities: async (
    minEv = 0.02,
    minConfidence = "MEDIUM"
  ): Promise<{ opportunities: PredictionResult[]; count: number }> => {
    return fetchAPI<{ opportunities: PredictionResult[]; count: number }>(
      `/value?min_ev=${minEv}&min_confidence=${minConfidence}`
    );
  },
};

export const longbetApi = {
  generate: async (params: {
    slip_type?: string;
    min_probability?: number;
    max_selections?: number;
    min_ev?: number;
  } = {}): Promise<{ slip_type: string; total_candidates: number; slips: LongBetSlip[] }> => {
    const searchParams = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined) searchParams.append(k, String(v));
    });
    return fetchAPI<{ slip_type: string; total_candidates: number; slips: LongBetSlip[] }>(
      `/longbets?${searchParams}`
    );
  },
};

export const healthApi = {
  get: async (): Promise<HealthResponse> => {
    return fetchAPI<HealthResponse>("/system/health");
  },
  getAi: async (): Promise<AIHealth> => {
    return fetchAPI<AIHealth>("/ai/chat");
  },
};

export const aiApi = {
  chat: async (
    message: string,
    taskType = "fast_analysis"
  ): Promise<{
    success: boolean;
    content: string;
    model: string;
    provider: string;
    latency_ms: number;
    tokens: number;
    error?: string;
  }> => {
    return fetchAPI("/ai/chat", {
      method: "POST",
      body: JSON.stringify({ message, task_type: taskType, max_tokens: 400 }),
    });
  },
};

export const leaguesApi = {
  getAll: async (): Promise<{ leagues: Array<{ name: string; tier: number; country: string; code: string }> }> => {
    return fetchAPI("/leagues");
  },
};

export const teamsApi = {
  getAll: async (params?: { search?: string }): Promise<{ count: number; teams: Array<{ name: string; competition: string; elo: number }> }> => {
    const search = params?.search ? `?search=${params.search}` : "";
    return fetchAPI(`/teams${search}`);
  },
};

export function marketLabel(market: string): string {
  const labels: Record<string, string> = {
    HOME_WIN: "Home Win",
    DRAW: "Draw",
    AWAY_WIN: "Away Win",
    BTTS_YES: "BTTS Yes",
    BTTS_NO: "BTTS No",
    OVER_05: "Over 0.5",
    OVER_15: "Over 1.5",
    OVER_25: "Over 2.5",
    OVER_35: "Over 3.5",
    UNDER_25: "Under 2.5",
    UNDER_35: "Under 3.5",
    HOME_OVER_05: "Home Over 0.5",
    HOME_OVER_15: "Home Over 1.5",
    AWAY_OVER_05: "Away Over 0.5",
    FIRST_TO_SCORE_HOME: "Home First Goal",
    FIRST_TO_SCORE_AWAY: "Away First Goal",
    CORNERS_OVER_95: "Corners Over 9.5",
    CARDS_OVER_35: "Cards Over 3.5",
  };
  return labels[market] || market.replace(/_/g, " ");
}

export function confidenceColor(conf: string): string {
  if (conf === "HIGH") return "text-green-400 bg-green-500/20";
  if (conf === "MEDIUM") return "text-yellow-400 bg-yellow-500/20";
  return "text-red-400 bg-red-500/20";
}

export function qualityColor(q: string): string {
  if (q === "A_PLUS" || q === "A") return "text-green-400";
  if (q === "B") return "text-yellow-400";
  if (q === "C") return "text-orange-400";
  return "text-red-400";
}

export function statusColor(s: string): string {
  if (s === "QUALIFIED_VALUE") return "text-emerald-400 bg-emerald-500/20";
  if (s === "MONITOR") return "text-yellow-400 bg-yellow-500/20";
  return "text-slate-400 bg-slate-500/20";
}
