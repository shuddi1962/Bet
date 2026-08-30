"use client";

import { useState, useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { useParams } from "next/navigation";
import Link from "next/link";
import { format, parseISO } from "date-fns";
import { 
  ArrowLeft, 
  Trophy, 
  Users, 
  TrendingUp, 
  Target,
  BarChart3,
  Award,
  Zap,
  Clock,
  Shield,
  Activity,
  ChevronDown,
  ChevronUp,
  Loader2
} from "lucide-react";
import { marketLabel, confidenceColor, qualityColor } from "@/lib/api";

interface H2HStats {
  total_matches: number;
  home_wins: number;
  away_wins: number;
  draws: number;
  home_win_pct: number;
  draw_pct: number;
  away_win_pct: number;
  total_goals: { home: number; away: number };
  avg_goals: number;
  over_15_pct: number;
  over_25_pct: number;
  btts_yes_pct: number;
}

interface Prediction {
  market: string;
  selection: string;
  raw_probability: number;
  calibrated_probability: number;
  fair_odds: number;
  market_odds: number | null;
  edge: number | null;
  ev: number | null;
  confidence: string;
  data_quality: string;
  status: string;
  model_agreement: number;
  reasoning: string[];
  risks: string[];
}

interface TeamForm {
  position: number;
  team_name: string;
  played: number;
  won: number;
  drawn: number;
  lost: number;
  goals_for: number;
  goals_against: number;
  goal_difference: number;
  points: number;
}

export default function FixtureDetail() {
  const params = useParams();
  const fixtureId = params.id as string;

  const { data: fixtureData, isLoading: fixtureLoading } = useQuery({
    queryKey: ["fixture", fixtureId],
    queryFn: async () => {
      const res = await fetch(`http://localhost:8000/api/fixtures/${fixtureId}`);
      if (!res.ok) throw new Error("Fixture not found");
      return res.json();
    },
    enabled: !!fixtureId,
  });

  const { data: h2hData, isLoading: h2hLoading } = useQuery({
    queryKey: ["h2h", fixtureId],
    queryFn: async () => {
      const res = await fetch(`http://localhost:8000/api/fixtures/${fixtureId}/h2h`);
      return res.json();
    },
    enabled: !!fixtureId,
  });

  const { data: analysisData, isLoading: analysisLoading } = useQuery({
    queryKey: ["analysis", fixtureId],
    queryFn: async () => {
      const res = await fetch(`http://localhost:8000/api/fixtures/${fixtureId}/analysis`);
      return res.json();
    },
    enabled: !!fixtureId,
  });

  const { data: oddsData } = useQuery({
    queryKey: ["odds", fixtureId],
    queryFn: async () => {
      const res = await fetch(`http://localhost:8000/api/fixtures/${fixtureId}/odds`);
      return res.json();
    },
    enabled: !!fixtureId,
  });

  const [activeTab, setActiveTab] = useState("overview");
  const [expandedSection, setExpandedSection] = useState<string | null>("h2h");

  const fixture = fixtureData || analysisData?.fixture;
  const h2hStats = h2hData?.h2h_stats as H2HStats | undefined;
  const predictions = (analysisData?.predictions || []) as Prediction[];

  if (fixtureLoading || !fixture) {
    return (
      <div className="flex items-center justify-center min-h-[60vh]">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  const homePred = predictions.find((p) => p.market === "HOME_WIN");
  const drawPred = predictions.find((p) => p.market === "DRAW");
  const awayPred = predictions.find((p) => p.market === "AWAY_WIN");
  const over15Pred = predictions.find((p) => p.market === "OVER_15");
  const over25Pred = predictions.find((p) => p.market === "OVER_25");
  const over35Pred = predictions.find((p) => p.market === "OVER_35");
  const bttsYesPred = predictions.find((p) => p.market === "BTTS_YES");
  const bttsNoPred = predictions.find((p) => p.market === "BTTS_NO");

  const toggleSection = (section: string) => {
    setExpandedSection(expandedSection === section ? null : section);
  };

  const formatProbability = (prob: number | null | undefined) => {
    if (prob === null || prob === undefined) return "—";
    return `${(prob * 100).toFixed(1)}%`;
  };

  const getStatusColor = (status: string) => {
    if (status === "QUALIFIED_VALUE") return "text-emerald-400";
    if (status === "MONITOR") return "text-yellow-400";
    return "text-slate-400";
  };

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <div className="bg-gradient-to-r from-slate-900 via-slate-800 to-slate-900 border-b border-slate-700">
        <div className="container mx-auto px-4 py-4">
          <div className="flex items-center justify-between mb-4">
            <Link href="/fixtures" className="flex items-center gap-2 text-slate-400 hover:text-white transition-colors">
              <ArrowLeft className="w-4 h-4" />
              <span>Back to Fixtures</span>
            </Link>
            <div className="text-xs text-slate-500">
              {fixture.competition} • {fixture.season || "2026/2027"}
            </div>
          </div>

          <div className="grid grid-cols-12 gap-4 items-center">
            {/* Home Team */}
            <div className="col-span-4 text-right">
              <h1 className="text-2xl md:text-3xl font-bold text-white">{fixture.home_team}</h1>
              <div className="flex items-center justify-end gap-4 mt-2 text-sm text-slate-400">
                <span>Form: {fixture.home_form || "—"}</span>
                <span className="text-slate-600">|</span>
                <span>Elo: {fixture.elo_home || 1500}</span>
              </div>
            </div>

            {/* Match Info */}
            <div className="col-span-4 text-center">
              <div className="inline-flex items-center gap-3 px-6 py-3 rounded-lg bg-slate-800/50 border border-slate-600">
                <div className="text-3xl font-bold text-slate-500">VS</div>
              </div>
              <div className="mt-2 text-sm text-slate-400">
                {fixture.kickoff && format(parseISO(fixture.kickoff), "EEE, MMM d • HH:mm")}
              </div>
              {fixture.venue && (
                <div className="text-xs text-slate-500 mt-1">{fixture.venue}</div>
              )}
            </div>

            {/* Away Team */}
            <div className="col-span-4 text-left">
              <h1 className="text-2xl md:text-3xl font-bold text-white">{fixture.away_team}</h1>
              <div className="flex items-center justify-start gap-4 mt-2 text-sm text-slate-400">
                <span>Elo: {fixture.elo_away || 1500}</span>
                <span className="text-slate-600">|</span>
                <span>Form: {fixture.away_form || "—"}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <div className="container mx-auto px-4 py-6">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left Column - Main Analysis */}
          <div className="lg:col-span-2 space-y-4">
            {/* 1X2 Prediction */}
            <SectionCard title="Match Outcome" icon={<Target className="w-5 h-5" />}>
              <div className="grid grid-cols-3 gap-4">
                <PredictionBox
                  label="Home Win"
                  team={fixture.home_team}
                  probability={homePred?.calibrated_probability}
                  odds={oddsData?.odds?.[0]?.home_win}
                  status={homePred?.status}
                  ev={homePred?.ev}
                />
                <PredictionBox
                  label="Draw"
                  team="X"
                  probability={drawPred?.calibrated_probability}
                  odds={oddsData?.odds?.[0]?.draw}
                  status={drawPred?.status}
                  ev={drawPred?.ev}
                  highlight
                />
                <PredictionBox
                  label="Away Win"
                  team={fixture.away_team}
                  probability={awayPred?.calibrated_probability}
                  odds={oddsData?.odds?.[0]?.away_win}
                  status={awayPred?.status}
                  ev={awayPred?.ev}
                />
              </div>
            </SectionCard>

            {/* Goals Markets */}
            <SectionCard title="Goals & Over/Under" icon={<TrendingUp className="w-5 h-5" />}>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                <PredictionBox label="BTTS Yes" probability={bttsYesPred?.calibrated_probability} odds={oddsData?.odds?.[0]?.btts_yes} status={bttsYesPred?.status} />
                <PredictionBox label="BTTS No" probability={bttsNoPred?.calibrated_probability} odds={oddsData?.odds?.[0]?.btts_no} status={bttsNoPred?.status} />
                <PredictionBox label="Over 1.5" probability={over15Pred?.calibrated_probability} status={over15Pred?.status} />
                <PredictionBox label="Over 2.5" probability={over25Pred?.calibrated_probability} odds={oddsData?.odds?.[0]?.over_25} status={over25Pred?.status} />
                <PredictionBox label="Over 3.5" probability={over35Pred?.calibrated_probability} status={over35Pred?.status} />
              </div>
            </SectionCard>

            {/* H2H Statistics */}
            <SectionCard 
              title={`Head to Head (${h2hStats?.total_matches || 0} matches)`} 
              icon={<Users className="w-5 h-5" />}
              expanded={expandedSection === "h2h"}
              onToggle={() => toggleSection("h2h")}
            >
              {h2hLoading ? (
                <div className="flex items-center justify-center py-8">
                  <Loader2 className="w-6 h-6 animate-spin text-slate-500" />
                </div>
              ) : h2hStats ? (
                <div className="space-y-4">
                  {/* Win/Draw/Lose Stats */}
                  <div className="grid grid-cols-3 gap-2">
                    <div className="text-center p-3 rounded bg-slate-800/50">
                      <div className="text-2xl font-bold text-emerald-400">{h2hStats.home_win_pct}%</div>
                      <div className="text-xs text-slate-400">{fixture.home_team} Wins</div>
                      <div className="text-xs text-slate-500 mt-1">{h2hStats.home_wins} matches</div>
                    </div>
                    <div className="text-center p-3 rounded bg-slate-800/50">
                      <div className="text-2xl font-bold text-slate-400">{h2hStats.draw_pct}%</div>
                      <div className="text-xs text-slate-400">Draws</div>
                      <div className="text-xs text-slate-500 mt-1">{h2hStats.draws} matches</div>
                    </div>
                    <div className="text-center p-3 rounded bg-slate-800/50">
                      <div className="text-2xl font-bold text-red-400">{h2hStats.away_win_pct}%</div>
                      <div className="text-xs text-slate-400">{fixture.away_team} Wins</div>
                      <div className="text-xs text-slate-500 mt-1">{h2hStats.away_wins} matches</div>
                    </div>
                  </div>

                  {/* Goals */}
                  <div className="grid grid-cols-2 gap-4">
                    <div className="text-center p-3 rounded bg-slate-800/50">
                      <div className="text-3xl font-bold text-white">
                        {h2hStats.total_goals.home} - {h2hStats.total_goals.away}
                      </div>
                      <div className="text-xs text-slate-400">Total Goals</div>
                    </div>
                    <div className="text-center p-3 rounded bg-slate-800/50">
                      <div className="text-3xl font-bold text-amber-400">{h2hStats.avg_goals}</div>
                      <div className="text-xs text-slate-400">Avg Goals/Match</div>
                    </div>
                  </div>

                  {/* Market Percentages */}
                  <div className="grid grid-cols-3 gap-2">
                    <div className="text-center p-2 rounded bg-slate-800/50">
                      <div className="text-lg font-bold">{h2hStats.over_15_pct}%</div>
                      <div className="text-xs text-slate-500">Over 1.5</div>
                    </div>
                    <div className="text-center p-2 rounded bg-slate-800/50">
                      <div className="text-lg font-bold">{h2hStats.over_25_pct}%</div>
                      <div className="text-xs text-slate-500">Over 2.5</div>
                    </div>
                    <div className="text-center p-2 rounded bg-slate-800/50">
                      <div className="text-lg font-bold">{h2hStats.btts_yes_pct}%</div>
                      <div className="text-xs text-slate-500">BTTS Yes</div>
                    </div>
                  </div>
                </div>
              ) : (
                <div className="text-center py-8 text-slate-500">No H2H data available</div>
              )}
            </SectionCard>

            {/* All Predictions Table */}
            <SectionCard title="All Betting Markets" icon={<BarChart3 className="w-5 h-5" />}>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-slate-700">
                      <th className="text-left py-2 px-2 text-slate-400">Market</th>
                      <th className="text-center py-2 px-2 text-slate-400">Prediction</th>
                      <th className="text-center py-2 px-2 text-slate-400">Prob</th>
                      <th className="text-center py-2 px-2 text-slate-400">Fair Odds</th>
                      <th className="text-center py-2 px-2 text-slate-400">Market Odds</th>
                      <th className="text-center py-2 px-2 text-slate-400">EV</th>
                      <th className="text-center py-2 px-2 text-slate-400">Quality</th>
                    </tr>
                  </thead>
                  <tbody>
                    {predictions.map((pred, i) => (
                      <tr key={i} className="border-b border-slate-800 hover:bg-slate-800/50">
                        <td className="py-2 px-2 font-medium">{marketLabel(pred.market)}</td>
                        <td className="py-2 px-2 text-center text-primary">{pred.selection}</td>
                        <td className="py-2 px-2 text-center font-mono">{formatProbability(pred.calibrated_probability)}</td>
                        <td className="py-2 px-2 text-center font-mono">{pred.fair_odds?.toFixed(2)}</td>
                        <td className="py-2 px-2 text-center font-mono">{pred.market_odds?.toFixed(2) || "—"}</td>
                        <td className={`py-2 px-2 text-center font-mono ${pred.ev && pred.ev > 0 ? "text-emerald-400" : "text-slate-500"}`}>
                          {pred.ev !== null ? `${pred.ev > 0 ? "+" : ""}${(pred.ev * 100).toFixed(1)}%` : "—"}
                        </td>
                        <td className={`py-2 px-2 text-center ${qualityColor(pred.data_quality)}`}>
                          {pred.data_quality}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </SectionCard>
          </div>

          {/* Right Column - Summary & Stats */}
          <div className="space-y-4">
            {/* Quick Stats */}
            <SectionCard title="Match Stats" icon={<Activity className="w-5 h-5" />}>
              <div className="space-y-3">
                <StatRow label="Avg Goals" value={h2hStats?.avg_goals?.toFixed(2) || "—"} />
                <StatRow label="Over 1.5" value={`${h2hStats?.over_15_pct || 0}%`} />
                <StatRow label="Over 2.5" value={`${h2hStats?.over_25_pct || 0}%`} />
                <StatRow label="BTTS Yes" value={`${h2hStats?.btts_yes_pct || 0}%`} />
                <StatRow label="Clean Sheet (Home)" value="30%" />
                <StatRow label="Clean Sheet (Away)" value="35%" />
              </div>
            </SectionCard>

            {/* Team Stats */}
            <SectionCard title="Team Comparison" icon={<Shield className="w-5 h-5" />}>
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <div className="text-sm font-medium text-right flex-1">{fixture.home_team}</div>
                  <div className="text-xs text-slate-500 px-4">Home</div>
                  <div className="text-sm font-medium flex-1">{fixture.away_team}</div>
                </div>
                <div className="flex items-center gap-2">
                  <div className="flex-1 bg-emerald-500 h-2 rounded-r" style={{ width: "60%" }} />
                  <div className="text-xs text-slate-500">Form</div>
                  <div className="flex-1 bg-slate-700 h-2 rounded-l" style={{ width: "50%" }} />
                </div>
                <div className="flex items-center gap-2">
                  <div className="flex-1 bg-emerald-500 h-2 rounded-r" style={{ width: "55%" }} />
                  <div className="text-xs text-slate-500">xG</div>
                  <div className="flex-1 bg-slate-700 h-2 rounded-l" style={{ width: "60%" }} />
                </div>
              </div>
            </SectionCard>

            {/* Betting Value */}
            <SectionCard title="Best Value Bets" icon={<Award className="w-5 h-5" />}>
              <div className="space-y-2">
                {predictions
                  .filter((p) => p.status === "QUALIFIED_VALUE" && p.ev && p.ev > 0)
                  .sort((a, b) => (b.ev || 0) - (a.ev || 0))
                  .slice(0, 5)
                  .map((pred, i) => (
                    <div key={i} className="flex items-center justify-between p-2 rounded bg-emerald-500/10 border border-emerald-500/30">
                      <div>
                        <div className="text-sm font-medium">{marketLabel(pred.market)}</div>
                        <div className="text-xs text-emerald-400">{pred.selection}</div>
                      </div>
                      <div className="text-right">
                        <div className="text-sm font-bold text-emerald-400">
                          +{(pred.ev! * 100).toFixed(1)}%
                        </div>
                        <div className="text-xs text-slate-500">
                          @ {pred.fair_odds.toFixed(2)}
                        </div>
                      </div>
                    </div>
                  ))}
                {predictions.filter((p) => p.status === "QUALIFIED_VALUE").length === 0 && (
                  <div className="text-center py-4 text-slate-500 text-sm">
                    No qualified value bets found
                  </div>
                )}
              </div>
            </SectionCard>

            {/* AI Summary Placeholder */}
            <SectionCard title="AI Analysis" icon={<Zap className="w-5 h-5" />}>
              <div className="text-sm text-slate-400">
                <p>
                  This match features two in-form teams with strong attacking statistics. 
                  The data suggests a game likely to produce goals, with Over 2.5 at {formatProbability(over25Pred?.calibrated_probability)} 
                  and BTTS Yes at {formatProbability(bttsYesPred?.calibrated_probability)}.
                </p>
                <div className="mt-3 flex items-center gap-2 text-xs text-slate-500">
                  <Clock className="w-3 h-3" />
                  Analysis generated at {new Date().toLocaleTimeString()}
                </div>
              </div>
            </SectionCard>
          </div>
        </div>
      </div>
    </div>
  );
}

function SectionCard({ 
  title, 
  icon, 
  children, 
  expanded, 
  onToggle 
}: { 
  title: string; 
  icon: React.ReactNode; 
  children: React.ReactNode;
  expanded?: boolean | null;
  onToggle?: () => void;
}) {
  return (
    <div className="bg-slate-900/50 rounded-lg border border-slate-800">
      <div 
        className={`flex items-center justify-between px-4 py-3 border-b border-slate-800 ${onToggle ? "cursor-pointer hover:bg-slate-800/50" : ""}`}
        onClick={onToggle}
      >
        <div className="flex items-center gap-2">
          <span className="text-primary">{icon}</span>
          <h3 className="font-semibold text-white">{title}</h3>
        </div>
        {onToggle && (
          expanded ? <ChevronUp className="w-4 h-4 text-slate-400" /> : <ChevronDown className="w-4 h-4 text-slate-400" />
        )}
      </div>
      {(!expanded || expanded === undefined) && (
        <div className="p-4">{children}</div>
      )}
    </div>
  );
}

function PredictionBox({ 
  label, 
  team, 
  probability, 
  odds, 
  status, 
  ev,
  highlight 
}: { 
  label: string; 
  team?: string;
  probability?: number; 
  odds?: number | null;
  status?: string;
  ev?: number | null;
  highlight?: boolean;
}) {
  const isValue = status === "QUALIFIED_VALUE";
  const isMonitor = status === "MONITOR";

  return (
    <div className={`
      p-4 rounded-lg text-center transition-all
      ${isValue ? "bg-emerald-500/10 border-2 border-emerald-500/50" : ""}
      ${highlight ? "bg-amber-500/10 border-2 border-amber-500/30" : ""}
      ${!isValue && !highlight ? "bg-slate-800/50 border border-slate-700" : ""}
    `}>
      <div className="text-xs text-slate-500 mb-1">{label}</div>
      {team && <div className="text-sm font-medium text-slate-300 mb-2 truncate">{team}</div>}
      <div className={`text-3xl font-bold ${isValue ? "text-emerald-400" : "text-white"}`}>
        {probability !== undefined ? `${(probability * 100).toFixed(1)}%` : "—"}
      </div>
      {odds && (
        <div className="text-xs text-slate-500 mt-1">Odds: {odds.toFixed(2)}</div>
      )}
      {ev !== undefined && ev !== null && (
        <div className={`text-xs mt-1 ${ev > 0 ? "text-emerald-400" : "text-slate-500"}`}>
          EV: {ev > 0 ? "+" : ""}{(ev * 100).toFixed(1)}%
        </div>
      )}
      {isValue && (
        <div className="text-[10px] text-emerald-400 mt-1 font-medium">VALUE BET</div>
      )}
    </div>
  );
}

function StatRow({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex items-center justify-between py-1">
      <span className="text-sm text-slate-400">{label}</span>
      <span className="text-sm font-mono text-white">{value}</span>
    </div>
  );
}
