"use client";

import { useQuery } from "@tanstack/react-query";
import { healthApi, api } from "@/lib/api";
import { Cpu, Activity, Zap, ChevronDown } from "lucide-react";

export default function ModelsPage() {
  const { data: health } = useQuery({
    queryKey: ["health"],
    queryFn: healthApi.get,
  });
  const { data: perf } = useQuery({
    queryKey: ["model-perf"],
    queryFn: async () => {
      const { data } = await api.get("/api/models/performance");
      return data;
    },
  });

  const models = perf?.models || {};
  const ensWeights = perf?.ensemble_weights || {};

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight flex items-center gap-3">
          <Cpu className="w-8 h-8 text-purple-400" />
          Model Lab
        </h1>
        <p className="text-sm text-muted-foreground mt-1">
          Prediction engine baseline models and ensemble configuration
        </p>
      </div>

      {/* Ensemble Weights */}
      <div className="p-6 rounded-lg bg-card border border-border">
        <h2 className="text-lg font-semibold mb-4">Ensemble Configuration</h2>
        <div className="space-y-3">
          {Object.entries(ensWeights).map(([model, weight]: [string, any]) => (
            <div key={model} className="flex items-center gap-4">
              <div className="w-32 text-sm font-medium capitalize">{model.replace(/_/g, " ")}</div>
              <div className="flex-1 h-3 bg-secondary rounded-full overflow-hidden">
                <div
                  className={`h-full rounded-full ${
                    model === "dixon_coles" ? "bg-emerald-500" :
                    model === "poisson" ? "bg-blue-500" : "bg-purple-500"
                  }`}
                  style={{ width: `${Number(weight) * 100}%` }}
                />
              </div>
              <div className="w-16 text-right text-sm font-mono">{(Number(weight) * 100).toFixed(0)}%</div>
            </div>
          ))}
        </div>
        <p className="text-xs text-muted-foreground mt-4">
          Calibration method: {perf?.calibration_method || "platt-v1"} • Predictions in cache: {health?.predictions_in_cache || 0}
        </p>
      </div>

      {/* Model Performance */}
      <div className="p-6 rounded-lg bg-card border border-border">
        <h2 className="text-lg font-semibold mb-4">Model Performance Metrics</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border text-left">
                <th className="py-2 pr-4 text-muted-foreground font-medium">Model</th>
                <th className="py-2 pr-4 text-muted-foreground font-medium">Brier Score ↓</th>
                <th className="py-2 pr-4 text-muted-foreground font-medium">Log Loss ↓</th>
                <th className="py-2 text-muted-foreground font-medium">Calibration</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(models).map(([model, metrics]: [string, any]) => (
                <tr key={model} className="border-b border-border/50">
                  <td className="py-2.5 pr-4 font-medium capitalize">{model.replace(/_/g, " ")}</td>
                  <td className="py-2.5 pr-4 font-mono">{(metrics.brier || 0).toFixed(3)}</td>
                  <td className="py-2.5 pr-4 font-mono">{(metrics.logloss || 0).toFixed(3)}</td>
                  <td className="py-2.5">
                    <div className="flex items-center gap-2">
                      <div className="w-20 h-2 bg-secondary rounded-full overflow-hidden">
                        <div className="h-full bg-emerald-500" style={{ width: `${(metrics.calibration || 0) * 100}%` }} />
                      </div>
                      <span className="text-xs font-mono">{(metrics.calibration || 0).toFixed(2)}</span>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Available Markets */}
      <div className="p-6 rounded-lg bg-card border border-border">
        <h2 className="text-lg font-semibold mb-4">Available Markets</h2>
        <div className="grid grid-cols-3 md:grid-cols-5 gap-2">
          {[
            "HOME_WIN", "DRAW", "AWAY_WIN", "BTTS_YES", "BTTS_NO",
            "OVER_05", "OVER_15", "OVER_25", "OVER_35", "UNDER_25",
            "UNDER_35", "HOME_OVER_05", "HOME_OVER_15", "AWAY_OVER_05",
            "FIRST_TO_SCORE_HOME", "FIRST_TO_SCORE_AWAY", "CORNERS_OVER_95", "CARDS_OVER_35",
          ].map((m) => (
            <div key={m} className="px-3 py-2 rounded bg-secondary text-xs font-mono text-center">
              {m.replace(/_/g, " ")}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
