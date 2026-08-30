"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { valueApi, marketLabel } from "@/lib/api";
import { BarChart3, Filter, TrendingUp } from "lucide-react";
import Link from "next/link";

export default function ValuePage() {
  const [minEV, setMinEV] = useState(0.03);
  const [minConf, setMinConf] = useState("MEDIUM");

  const { data, isLoading } = useQuery({
    queryKey: ["value", minEV, minConf],
    queryFn: () => valueApi.getOpportunities(minEV, minConf),
  });

  const opportunities = data?.opportunities || [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight flex items-center gap-3">
          <BarChart3 className="w-8 h-8 text-emerald-400" />
          Value Opportunities
        </h1>
        <p className="text-sm text-muted-foreground mt-1">
          {opportunities.length} qualified value opportunities at min {minEV >= 0 ? "+" : ""}{(minEV * 100).toFixed(0)}% EV
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 p-4 rounded-lg bg-card border border-border">
        <div>
          <label className="text-xs text-muted-foreground font-mono uppercase tracking-wider">
            Min EV: {minEV >= 0 ? "+" : ""}{(minEV * 100).toFixed(1)}%
          </label>
          <input type="range" min="0" max="0.40" step="0.005" value={minEV}
            onChange={(e) => setMinEV(Number(e.target.value))} className="w-full mt-2" />
        </div>
        <div>
          <label className="text-xs text-muted-foreground font-mono uppercase tracking-wider">Min Confidence</label>
          <select value={minConf} onChange={(e) => setMinConf(e.target.value)}
            className="w-full mt-1 px-3 py-1.5 rounded-md bg-background border border-border text-sm">
            {["LOW", "MEDIUM", "HIGH"].map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>
        </div>
        <div className="flex items-end">
          <div className="p-3 rounded-md bg-emerald-500/10 border border-emerald-500/30 w-full text-center">
            <div className="text-2xl font-bold text-emerald-400">{opportunities.length}</div>
            <div className="text-xs text-muted-foreground">Opportunities</div>
          </div>
        </div>
      </div>

      {isLoading ? (
        <div className="space-y-2">
          {[...Array(8)].map((_, i) => <div key={i} className="h-24 rounded-lg bg-card animate-pulse" />)}
        </div>
      ) : opportunities.length === 0 ? (
        <div className="p-12 rounded-lg bg-card border border-border text-center">
          <TrendingUp className="w-12 h-12 mx-auto text-muted-foreground mb-4" />
          <p className="text-muted-foreground">No value opportunities found</p>
          <p className="text-sm text-muted-foreground mt-2">Lower the EV threshold or run the daily pipeline</p>
        </div>
      ) : (
        <div className="space-y-2">
          {opportunities.map((opp, i) => (
            <div key={i} className="p-4 rounded-lg bg-emerald-500/5 border border-emerald-500/30">
              <div className="flex items-center justify-between gap-4">
                <div className="flex-1">
                  <div className="flex items-center gap-2 text-[10px] text-muted-foreground font-mono uppercase tracking-wider mb-1">
                    <span>{opp.competition}</span>
                    <span>•</span>
                    <span>{marketLabel(opp.market)}</span>
                  </div>
                  {opp.fixture_id ? (
                    <Link href={`/fixtures/${opp.fixture_id}`} className="font-medium hover:text-primary">
                      {opp.home_team} vs {opp.away_team}
                    </Link>
                  ) : (
                    <p className="font-medium">{opp.home_team} vs {opp.away_team}</p>
                  )}
                  <p className="text-xs text-muted-foreground mt-0.5">
                    {opp.selection} • {(opp.calibrated_probability * 100).toFixed(1)}% probability
                  </p>
                </div>
                <div className="grid grid-cols-3 gap-4 text-right text-xs font-mono">
                  <div>
                    <div className="text-[10px] text-muted-foreground uppercase">Fair</div>
                    <div className="text-sm">{opp.fair_odds.toFixed(2)}</div>
                  </div>
                  <div>
                    <div className="text-[10px] text-muted-foreground uppercase">Market</div>
                    <div className="text-sm">{opp.market_odds?.toFixed(2) ?? "—"}</div>
                  </div>
                  <div>
                    <div className="text-[10px] text-emerald-400 uppercase">EV</div>
                    <div className="text-sm font-bold text-emerald-400">
                      {opp.ev !== null ? `+${(opp.ev * 100).toFixed(1)}%` : "—"}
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
