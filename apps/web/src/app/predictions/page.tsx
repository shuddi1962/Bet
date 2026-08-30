"use client";

import { useState, useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { predictionsApi, marketLabel } from "@/lib/api";
import { Brain, Filter, TrendingUp } from "lucide-react";
import Link from "next/link";

const MARKETS = [
  "ALL", "HOME_WIN", "AWAY_WIN", "DRAW",
  "BTTS_YES", "OVER_15", "OVER_25", "OVER_35", "UNDER_25",
  "HOME_OVER_05", "AWAY_OVER_05"
];

export default function PredictionsPage() {
  const [market, setMarket] = useState("ALL");
  const [minProb, setMinProb] = useState(0.55);
  const [minEV, setMinEV] = useState(0.0);

  const { data, isLoading } = useQuery({
    queryKey: ["predictions", market, minProb, minEV],
    queryFn: () => predictionsApi.getTop({
      min_prob: minProb,
      min_ev: minEV,
      market: market === "ALL" ? undefined : market,
      limit: 100,
    }),
  });

  const predictions = data?.predictions || [];
  const qualifiedCount = predictions.filter((p) => p.status === "QUALIFIED_VALUE").length;
  const passCount = predictions.filter((p) => p.status === "PASS" || p.status === "INSUFFICIENT_DATA").length;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight flex items-center gap-3">
          <Brain className="w-8 h-8 text-primary" />
          All Predictions
        </h1>
        <p className="text-sm text-muted-foreground mt-1">
          {predictions.length} predictions • {qualifiedCount} qualified value • {passCount} PASS
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 p-4 rounded-lg bg-card border border-border">
        <div>
          <label className="text-xs text-muted-foreground font-mono uppercase tracking-wider">Market</label>
          <select
            value={market}
            onChange={(e) => setMarket(e.target.value)}
            className="w-full mt-1 px-3 py-1.5 rounded-md bg-background border border-border text-sm focus:outline-none focus:border-primary"
          >
            {MARKETS.map((m) => (
              <option key={m} value={m}>{m === "ALL" ? "All Markets" : marketLabel(m)}</option>
            ))}
          </select>
        </div>
        <div>
          <label className="text-xs text-muted-foreground font-mono uppercase tracking-wider">
            Min Probability: {(minProb * 100).toFixed(0)}%
          </label>
          <input
            type="range"
            min="0.3"
            max="0.95"
            step="0.05"
            value={minProb}
            onChange={(e) => setMinProb(Number(e.target.value))}
            className="w-full mt-2"
          />
        </div>
        <div>
          <label className="text-xs text-muted-foreground font-mono uppercase tracking-wider">
            Min EV: {minEV >= 0 ? "+" : ""}{(minEV * 100).toFixed(0)}%
          </label>
          <input
            type="range"
            min="-0.20"
            max="0.50"
            step="0.01"
            value={minEV}
            onChange={(e) => setMinEV(Number(e.target.value))}
            className="w-full mt-2"
          />
        </div>
      </div>

      {isLoading ? (
        <div className="space-y-2">
          {[...Array(10)].map((_, i) => (
            <div key={i} className="h-24 rounded-lg bg-card animate-pulse" />
          ))}
        </div>
      ) : predictions.length === 0 ? (
        <div className="p-12 rounded-lg bg-card border border-border text-center">
          <p className="text-muted-foreground">No predictions match your filters</p>
          <p className="text-sm text-muted-foreground mt-2">Run the daily pipeline to generate predictions</p>
        </div>
      ) : (
        <div className="space-y-2">
          {predictions.map((p, i) => (
            <div
              key={i}
              className={`p-4 rounded-lg border ${
                p.status === "QUALIFIED_VALUE" ? "bg-emerald-500/5 border-emerald-500/30" :
                p.status === "PASS" || p.status === "INSUFFICIENT_DATA" ? "bg-card border-border opacity-50" :
                "bg-card border-border"
              }`}
            >
              <div className="flex items-center justify-between gap-4">
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2 text-[10px] text-muted-foreground font-mono uppercase tracking-wider mb-1">
                    <span>{p.competition}</span>
                    <span>•</span>
                    <span>{marketLabel(p.market)}</span>
                  </div>
                  {p.fixture_id ? (
                    <Link href={`/fixtures/${p.fixture_id}`} className="font-medium hover:text-primary">
                      {p.home_team} vs {p.away_team}
                    </Link>
                  ) : (
                    <p className="font-medium">Match</p>
                  )}
                  <p className="text-xs text-muted-foreground mt-0.5">
                    Selection: <span className="text-primary">{p.selection}</span>
                  </p>
                </div>
                <div className="grid grid-cols-4 gap-3 text-right text-xs font-mono flex-shrink-0">
                  <div>
                    <div className="text-[10px] text-muted-foreground uppercase">Prob</div>
                    <div className="text-base font-bold">{(p.calibrated_probability * 100).toFixed(0)}%</div>
                  </div>
                  <div>
                    <div className="text-[10px] text-muted-foreground uppercase">Fair</div>
                    <div>{p.fair_odds.toFixed(2)}</div>
                  </div>
                  <div>
                    <div className="text-[10px] text-muted-foreground uppercase">Edge</div>
                    <div className={p.edge && p.edge > 0 ? "text-emerald-400" : "text-red-400"}>
                      {p.edge ? `${p.edge > 0 ? "+" : ""}${(p.edge * 100).toFixed(0)}pp` : "—"}
                    </div>
                  </div>
                  <div>
                    <div className="text-[10px] text-muted-foreground uppercase">EV</div>
                    <div className={p.ev && p.ev > 0 ? "text-emerald-400" : "text-red-400"}>
                      {p.ev !== null ? `${p.ev > 0 ? "+" : ""}${(p.ev * 100).toFixed(0)}%` : "—"}
                    </div>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
