"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { pipelineApi, fixturesApi, predictionsApi, longbetApi } from "@/lib/api";
import { format, parseISO } from "date-fns";
import { useState } from "react";
import {
  Trophy, TrendingUp, Target, Zap, RefreshCw, AlertCircle,
  CheckCircle2, Activity, Flame, Award, ChevronRight, Brain
} from "lucide-react";
import Link from "next/link";
import { marketLabel, statusColor, confidenceColor, qualityColor } from "@/lib/api";

export default function Dashboard() {
  const today = format(new Date(), "yyyy-MM-dd");
  const qc = useQueryClient();
  const [runningPipeline, setRunningPipeline] = useState(false);

  const { data: daily, isLoading: dailyLoading, refetch: refetchDaily } = useQuery({
    queryKey: ["daily", today],
    queryFn: () => pipelineApi.getDaily(today),
    refetchInterval: 60000,
  });

  const { data: fixturesData, isLoading: fixturesLoading } = useQuery({
    queryKey: ["fixtures", today],
    queryFn: () => fixturesApi.getAll(today),
  });

  const runPipeline = useMutation({
    mutationFn: () => pipelineApi.runDaily(today),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["daily", today] });
      qc.invalidateQueries({ queryKey: ["fixtures", today] });
    },
  });

  const handleRunPipeline = async () => {
    setRunningPipeline(true);
    try {
      await runPipeline.mutateAsync();
    } finally {
      setRunningPipeline(false);
    }
  };

  const fixtures = fixturesData?.fixtures || daily?.fixtures?.discovered ? (fixturesData?.fixtures || []) : [];
  const topSignals = daily?.top_signals || [];
  const dataQuality = daily?.data_quality || {};
  const predictions = daily?.predictions || {};
  const longbets = daily?.longbets || {};
  const recommendations = daily?.recommendations || [];
  const aiSummary = daily?.ai_summary;

  const highConfidenceCount = predictions.high_confidence || 0;
  const valueCount = predictions.value || 0;
  const passCount = predictions.pass || 0;
  const totalPredictions = predictions.total || 0;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Match Day Dashboard</h1>
          <p className="text-sm text-muted-foreground mt-1 font-mono">
            {format(new Date(), "EEEE, MMMM d, yyyy")} • {fixtures.length} fixtures discovered
          </p>
        </div>
        <button
          onClick={handleRunPipeline}
          disabled={runningPipeline}
          className="flex items-center gap-2 px-4 py-2 rounded-md bg-primary text-primary-foreground font-medium hover:bg-primary/90 transition-colors disabled:opacity-50"
        >
          <RefreshCw className={`w-4 h-4 ${runningPipeline ? "animate-spin" : ""}`} />
          {runningPipeline ? "Running pipeline..." : "Run Daily Pipeline"}
        </button>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
        <StatCard
          icon={<Trophy className="w-5 h-5" />}
          label="Fixtures"
          value={fixtures.length}
          color="blue"
          loading={fixturesLoading}
        />
        <StatCard
          icon={<Brain className="w-5 h-5" />}
          label="Predictions"
          value={totalPredictions}
          color="purple"
        />
        <StatCard
          icon={<Award className="w-5 h-5" />}
          label="High Confidence"
          value={highConfidenceCount}
          color="emerald"
        />
        <StatCard
          icon={<Target className="w-5 h-5" />}
          label="Value Bets"
          value={valueCount}
          color="amber"
        />
        <StatCard
          icon={<AlertCircle className="w-5 h-5" />}
          label="PASS"
          value={passCount}
          color="red"
        />
      </div>

      {/* Data Quality Bar */}
      {Object.keys(dataQuality).length > 0 && (
        <div className="p-4 rounded-lg bg-card border border-border">
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-sm font-semibold flex items-center gap-2">
              <Activity className="w-4 h-4 text-primary" />
              Data Quality Distribution
            </h2>
            <span className="text-xs text-muted-foreground font-mono">
              {Object.entries(dataQuality).map(([k, v]) => `${k}:${v}`).join("  ")}
            </span>
          </div>
          <div className="flex gap-1 h-3">
            {Object.entries(dataQuality).map(([quality, count]) => {
              const total = Object.values(dataQuality).reduce((a: number, b: any) => a + b, 0);
              const pct = (Number(count) / total) * 100;
              const colors: Record<string, string> = {
                A_PLUS: "bg-emerald-500",
                A: "bg-green-500",
                B: "bg-yellow-500",
                C: "bg-orange-500",
                D: "bg-red-500",
                INSUFFICIENT: "bg-slate-700",
              };
              return (
                <div
                  key={quality}
                  className={`${colors[quality] || "bg-slate-500"} rounded`}
                  style={{ width: `${pct}%` }}
                  title={`${quality}: ${count} (${pct.toFixed(0)}%)`}
                />
              );
            })}
          </div>
        </div>
      )}

      {/* AI Summary */}
      {aiSummary && (
        <div className="p-5 rounded-lg bg-gradient-to-br from-primary/10 to-emerald-500/5 border border-primary/30">
          <div className="flex items-center gap-2 mb-3">
            <Brain className="w-5 h-5 text-primary" />
            <h2 className="text-sm font-semibold">AI Daily Summary</h2>
            <span className="text-[10px] text-muted-foreground font-mono uppercase tracking-wider">Generated by OpenRouter</span>
          </div>
          <div className="text-sm text-foreground/90 whitespace-pre-wrap leading-relaxed">{aiSummary}</div>
        </div>
      )}

      {/* Recommendations */}
      {recommendations.length > 0 && (
        <div className="p-4 rounded-lg bg-card border border-border">
          <h2 className="text-sm font-semibold mb-3 flex items-center gap-2">
            <Flame className="w-4 h-4 text-amber-400" />
            Recommendations
          </h2>
          <ul className="space-y-1.5 text-sm">
            {recommendations.map((r, i) => (
              <li key={i} className="flex items-start gap-2 text-muted-foreground">
                <ChevronRight className="w-4 h-4 text-primary mt-0.5 flex-shrink-0" />
                <span>{r}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="grid lg:grid-cols-3 gap-6">
        {/* Top Signals */}
        <div className="lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold flex items-center gap-2">
              <Flame className="w-5 h-5 text-amber-500" />
              Top Signals
            </h2>
            <Link href="/predictions" className="text-xs text-primary hover:underline">
              View all →
            </Link>
          </div>
          {topSignals.length === 0 ? (
            <div className="p-8 rounded-lg bg-card border border-border text-center text-muted-foreground text-sm">
              {dailyLoading ? "Loading predictions..." : "No qualified value bets today. Run the pipeline to generate predictions."}
            </div>
          ) : (
            <div className="space-y-2">
              {topSignals.slice(0, 8).map((sig, i) => (
                <div
                  key={i}
                  className="p-3 rounded-lg bg-card border border-border hover:border-primary/40 transition-all"
                >
                  <div className="flex items-center justify-between gap-3">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 mb-1">
                        <span className="text-[10px] font-mono uppercase tracking-wider text-muted-foreground">
                          {sig.competition}
                        </span>
                        <span className="text-[10px] text-muted-foreground">•</span>
                        <span className="text-[10px] font-mono uppercase tracking-wider text-muted-foreground">
                          {marketLabel(sig.market)}
                        </span>
                      </div>
                      <p className="font-medium truncate">{sig.match}</p>
                      <p className="text-xs text-muted-foreground mt-0.5">
                        {sig.selection} • {sig.probability.toFixed(1)}% prob
                      </p>
                    </div>
                    <div className="text-right flex-shrink-0">
                      <div className="flex items-center gap-2 mb-1 justify-end">
                        <span className={`text-[10px] px-2 py-0.5 rounded ${confidenceColor(sig.confidence)}`}>
                          {sig.confidence}
                        </span>
                        <span className={`text-[10px] ${qualityColor(sig.data_quality)}`}>
                          {sig.data_quality}
                        </span>
                      </div>
                      <div className="text-sm font-mono">
                        <span className="text-emerald-400">+{sig.edge.toFixed(1)}pp</span> edge
                      </div>
                      <div className="text-[10px] text-muted-foreground font-mono">
                        Fair {sig.fair_odds.toFixed(2)}
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Quick Links / LongBets */}
        <div>
          <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
            <Zap className="w-5 h-5 text-primary" />
            LongBet Slips
          </h2>
          {Object.keys(longbets).length === 0 ? (
            <div className="p-6 rounded-lg bg-card border border-border text-center text-muted-foreground text-sm">
              No longbets yet.
            </div>
          ) : (
            <div className="space-y-2">
              {Object.entries(longbets).slice(0, 5).map(([type, slips]: [string, any]) => {
                const top = Array.isArray(slips) && slips.length > 0 ? slips[0] : null;
                if (!top) return null;
                return (
                  <Link
                    key={type}
                    href="/longbet"
                    className="block p-3 rounded-lg bg-card border border-border hover:border-primary/40 transition-all"
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-medium uppercase">{type}</span>
                      <ChevronRight className="w-4 h-4 text-muted-foreground" />
                    </div>
                    <div className="mt-1 text-xs text-muted-foreground font-mono">
                      {top.n_selections} picks • {top.combined_odds}x • {top.risk}
                    </div>
                  </Link>
                );
              })}
            </div>
          )}

          <h2 className="text-lg font-semibold mt-6 mb-4 flex items-center gap-2">
            <Trophy className="w-5 h-5 text-blue-400" />
            Upcoming
          </h2>
          <div className="space-y-2">
            {fixtures.slice(0, 5).map((f) => (
              <Link
                key={f.id}
                href={`/fixtures/${f.id}`}
                className="block p-3 rounded-lg bg-card border border-border hover:border-primary/40 transition-all"
              >
                <div className="flex items-center justify-between">
                  <div>
                    <p className="font-medium text-sm">{f.home_team}</p>
                    <p className="font-medium text-sm">{f.away_team}</p>
                  </div>
                  <div className="text-right text-xs text-muted-foreground font-mono">
                    {f.kickoff && format(parseISO(f.kickoff), "HH:mm")}
                    <div className="text-[10px]">{f.competition}</div>
                  </div>
                </div>
              </Link>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

function StatCard({ icon, label, value, color, loading }: { icon: React.ReactNode; label: string; value: number; color: string; loading?: boolean }) {
  const colors: Record<string, string> = {
    blue: "from-blue-500/20 to-blue-600/10 text-blue-400",
    purple: "from-purple-500/20 to-purple-600/10 text-purple-400",
    emerald: "from-emerald-500/20 to-emerald-600/10 text-emerald-400",
    amber: "from-amber-500/20 to-amber-600/10 text-amber-400",
    red: "from-red-500/20 to-red-600/10 text-red-400",
  };
  return (
    <div className={`p-4 rounded-lg bg-gradient-to-br ${colors[color]} border border-border`}>
      <div className="flex items-center gap-2 mb-2">
        {icon}
        <span className="text-xs text-muted-foreground uppercase tracking-wider">{label}</span>
      </div>
      <p className="text-3xl font-bold">
        {loading ? <span className="animate-pulse">—</span> : value}
      </p>
    </div>
  );
}
