"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { longbetApi, marketLabel } from "@/lib/api";
import { Layers, Target, AlertTriangle, Loader2 } from "lucide-react";

const SLIP_TYPES = [
  { value: "conservative", label: "Conservative (High Prob)" },
  { value: "balanced", label: "Balanced (Prob + Value)" },
  { value: "value", label: "Value (Positive EV)" },
  { value: "goals", label: "Goals Markets" },
  { value: "corners", label: "Corners Markets" },
  { value: "cards", label: "Cards Markets" },
];

export default function LongBetPage() {
  const [slipType, setSlipType] = useState("balanced");
  const [minProb, setMinProb] = useState(0.50);
  const [maxSelections, setMaxSelections] = useState(5);
  const [maxCorrelation, setMaxCorrelation] = useState(0.70);

  const { data, isLoading, isFetching } = useQuery({
    queryKey: ["longbet", slipType, minProb, maxSelections, maxCorrelation],
    queryFn: () => longbetApi.generate({
      slip_type: slipType,
      min_probability: minProb,
      max_selections: maxSelections,
      max_correlation: maxCorrelation,
    }),
  });

  const slips = data?.slips || [];
  const totalCandidates = data?.total_candidates || 0;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight flex items-center gap-3">
          <Layers className="w-8 h-8 text-primary" />
          LongBet Optimizer
        </h1>
        <p className="text-sm text-muted-foreground mt-1">
          {totalCandidates} qualified candidates • Build accumulator slips with correlation-aware optimization
        </p>
      </div>

      {/* Controls */}
      <div className="p-4 rounded-lg bg-card border border-border space-y-4">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="text-xs text-muted-foreground font-mono uppercase tracking-wider">Strategy</label>
            <select value={slipType} onChange={(e) => setSlipType(e.target.value)}
              className="w-full mt-1 px-3 py-1.5 rounded-md bg-background border border-border text-sm focus:outline-none focus:border-primary">
              {SLIP_TYPES.map((s) => (
                <option key={s.value} value={s.value}>{s.label}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-xs text-muted-foreground font-mono uppercase tracking-wider">
              Min Probability: {(minProb * 100).toFixed(0)}%
            </label>
            <input type="range" min="0.30" max="0.90" step="0.05" value={minProb}
              onChange={(e) => setMinProb(Number(e.target.value))} className="w-full mt-2" />
          </div>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="text-xs text-muted-foreground font-mono uppercase tracking-wider">
              Max Selections: {maxSelections}
            </label>
            <input type="range" min="2" max="10" step="1" value={maxSelections}
              onChange={(e) => setMaxSelections(Number(e.target.value))} className="w-full mt-2" />
          </div>
          <div>
            <label className="text-xs text-muted-foreground font-mono uppercase tracking-wider">
              Max Correlation: {(maxCorrelation * 100).toFixed(0)}%
            </label>
            <input type="range" min="0.10" max="0.95" step="0.05" value={maxCorrelation}
              onChange={(e) => setMaxCorrelation(Number(e.target.value))} className="w-full mt-2" />
          </div>
        </div>
      </div>

      {/* Info banner */}
      <div className="p-4 rounded-lg bg-amber-500/10 border border-amber-500/30 text-sm text-amber-300 flex items-start gap-3">
        <AlertTriangle className="w-5 h-5 flex-shrink-0 mt-0.5" />
        <div>
          <strong>Important:</strong> Accumulator selections are correlated, not independent.
          Joint probability is adjusted for correlation. These are analytical signals only —
          not guaranteed outcomes. Bet responsibly.
        </div>
      </div>

      {/* Results */}
      {isLoading || isFetching ? (
        <div className="p-12 text-center">
          <Loader2 className="w-8 h-8 mx-auto animate-spin text-muted-foreground mb-3" />
          <p className="text-muted-foreground">Building slips...</p>
        </div>
      ) : slips.length === 0 ? (
        <div className="p-12 rounded-lg bg-card border border-border text-center">
          <Target className="w-12 h-12 mx-auto text-muted-foreground mb-4" />
          <p className="text-muted-foreground">No qualifying slips found</p>
          <p className="text-sm text-muted-foreground mt-2">Try lowering the min probability or increasing max selections</p>
        </div>
      ) : (
        <div className="space-y-4">
          {slips.map((slip, i) => (
            <div key={i} className="rounded-lg bg-gradient-to-br from-card to-primary/5 border border-border overflow-hidden">
              <div className="p-4 flex items-center justify-between border-b border-border">
                <div className="flex items-center gap-4">
                  <div className="text-xs font-mono uppercase text-muted-foreground">#{i + 1}</div>
                  <div>
                    <div className="font-semibold">{slip.n_selections} selections</div>
                    <div className="text-xs text-muted-foreground font-mono">
                      Joint prob: {(slip.joint_probability * 100).toFixed(2)}%
                    </div>
                  </div>
                </div>
                <div className="grid grid-cols-3 gap-6 text-right">
                  <div>
                    <div className="text-[10px] text-muted-foreground uppercase font-mono">Combined Odds</div>
                    <div className="text-xl font-bold">{slip.combined_odds.toFixed(2)}x</div>
                  </div>
                  <div>
                    <div className="text-[10px] text-emerald-400 uppercase font-mono">Expected Value</div>
                    <div className={`text-xl font-bold ${slip.expected_value > 0 ? "text-emerald-400" : "text-red-400"}`}>
                      {slip.expected_value > 0 ? "+" : ""}{(slip.expected_value * 100).toFixed(1)}%
                    </div>
                  </div>
                  <div>
                    <div className="text-[10px] text-muted-foreground uppercase font-mono">Risk</div>
                    <div className={`text-xl font-bold ${slip.risk === "HIGH" || slip.risk === "HIGH_VARIANCE" ? "text-red-400" : slip.risk === "MEDIUM" ? "text-amber-400" : "text-green-400"}`}>
                      {slip.risk}
                    </div>
                  </div>
                </div>
              </div>
              {slip.warnings && slip.warnings.length > 0 && (
                <div className="px-4 py-2 bg-amber-500/5 border-b border-amber-500/20">
                  <div className="flex items-start gap-2 text-xs text-amber-300">
                    <AlertTriangle className="w-3 h-3 mt-0.5 flex-shrink-0" />
                    {slip.warnings.join(" • ")}
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
