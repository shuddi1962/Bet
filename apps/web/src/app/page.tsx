"use client";

import { useQuery } from "@tanstack/react-query";
import { fixturesApi, predictionsApi } from "@/lib/api";
import { format } from "date-fns";
import { Trophy, Target, Zap, RefreshCw, CheckCircle2, Award } from "lucide-react";
import Link from "next/link";
import { marketLabel, statusColor, confidenceColor } from "@/lib/api";

export default function Dashboard() {
  const today = format(new Date(), "yyyy-MM-dd");

  const { data: fixturesData, isLoading: fixturesLoading, refetch } = useQuery({
    queryKey: ["fixtures", today],
    queryFn: () => fixturesApi.getAll(today),
    refetchInterval: 300000,
  });

  const { data: predictionsData } = useQuery({
    queryKey: ["predictions", today],
    queryFn: () => predictionsApi.getTop({ min_ev: 0.02, limit: 10 }),
  });

  const fixtures = fixturesData?.fixtures || [];
  const predictions = predictionsData?.predictions || [];
  const leaguesCount = new Set(fixtures.map((f) => f.competition)).size;
  const highConfidence = predictions.filter((p) => p.confidence === "HIGH").length;
  const valueBets = predictions.filter((p) => p.ev && p.ev > 0.05).length;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Football Intelligence</h1>
          <p className="text-sm text-muted-foreground mt-1 font-mono">
            {format(new Date(), "EEEE, MMMM d, yyyy")} • {fixtures.length} fixtures • {leaguesCount} leagues
          </p>
        </div>
        <button
          onClick={() => refetch()}
          className="flex items-center gap-2 px-4 py-2 rounded-md bg-primary text-primary-foreground font-medium hover:bg-primary/90 transition-colors"
        >
          <RefreshCw className="w-4 h-4" />
          Refresh Data
        </button>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard icon={<Trophy className="w-5 h-5" />} label="Fixtures" value={fixtures.length} color="blue" loading={fixturesLoading} />
        <StatCard icon={<Target className="w-5 h-5" />} label="Predictions" value={predictions.length} color="purple" />
        <StatCard icon={<Award className="w-5 h-5" />} label="High Confidence" value={highConfidence} color="emerald" />
        <StatCard icon={<CheckCircle2 className="w-5 h-5" />} label="Value Bets" value={valueBets} color="amber" />
      </div>

      {/* Value Bets */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <CheckCircle2 className="w-5 h-5 text-emerald-400" />
            Best Value Bets
          </h2>
          <Link href="/predictions" className="text-xs text-primary hover:underline">View all</Link>
        </div>
        {predictions.length === 0 ? (
          <div className="p-8 rounded-lg bg-card border border-border text-center text-muted-foreground text-sm">
            No value bets found. Check back later!
          </div>
        ) : (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-3">
            {predictions.slice(0, 6).map((pred, i) => (
              <div key={i} className="p-4 rounded-lg bg-card border border-emerald-500/30 hover:border-emerald-500/50 transition-all">
                <div className="flex items-center gap-2 mb-2">
                  <span className="text-xs font-mono uppercase text-muted-foreground">{marketLabel(pred.market)}</span>
                  <span className={`text-[10px] px-2 py-0.5 rounded ${confidenceColor(pred.confidence)}`}>{pred.confidence}</span>
                </div>
                <p className="font-medium text-sm truncate">{pred.home_team} vs {pred.away_team}</p>
                <p className="text-xs text-primary mt-1">{pred.selection}</p>
                <div className="flex items-center justify-between mt-2 text-xs">
                  <span className="text-muted-foreground">{(pred.calibrated_probability * 100).toFixed(1)}% prob</span>
                  <span className="text-emerald-400 font-mono">+{((pred.ev || 0) * 100).toFixed(1)}% EV</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Upcoming Fixtures */}
      <div>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <Zap className="w-5 h-5 text-amber-400" />
            Upcoming Matches
          </h2>
          <Link href="/fixtures" className="text-xs text-primary hover:underline">View all fixtures</Link>
        </div>
        <div className="space-y-2">
          {fixtures.slice(0, 8).map((f) => (
            <Link key={f.id} href={`/fixtures/${f.id}`} className="block p-4 rounded-lg bg-card border border-border hover:border-primary/40 transition-all">
              <div className="flex items-center justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-[10px] font-mono uppercase text-muted-foreground">{f.competition}</span>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="font-medium">{f.home_team}</span>
                    <span className="text-xs text-muted-foreground">vs</span>
                    <span className="font-medium">{f.away_team}</span>
                  </div>
                </div>
                <div className="text-right text-xs font-mono text-muted-foreground">
                  {f.kickoff ? format(new Date(f.kickoff), "HH:mm") : "TBD"}
                </div>
              </div>
            </Link>
          ))}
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
