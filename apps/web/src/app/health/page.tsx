"use client";

import { useQuery } from "@tanstack/react-query";
import { healthApi } from "@/lib/api";
import { Activity, Zap, Database, CheckCircle2, AlertCircle } from "lucide-react";

export default function HealthPage() {
  const { data: health, isLoading } = useQuery({
    queryKey: ["system-health"],
    queryFn: () => healthApi.get(),
    refetchInterval: 30000,
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight flex items-center gap-2">
          <Activity className="w-8 h-8 text-emerald-400" />
          System Health
        </h1>
        <p className="text-sm text-muted-foreground mt-1">
          Platform status, data sources, and performance metrics
        </p>
      </div>

      {isLoading ? (
        <div className="text-center py-8 text-muted-foreground">Loading...</div>
      ) : (
        <>
          {/* Status Overview */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="p-4 rounded-lg bg-emerald-500/10 border border-emerald-500/30">
              <div className="text-2xl font-bold text-emerald-400 flex items-center gap-2">
                {health?.status === "healthy" ? <CheckCircle2 className="w-6 h-6" /> : <AlertCircle className="w-6 h-6" />}
                {health?.status || "Unknown"}
              </div>
              <div className="text-xs text-muted-foreground">System status</div>
            </div>
            <div className="p-4 rounded-lg bg-blue-500/10 border border-blue-500/30">
              <div className="text-2xl font-bold text-blue-400">{health?.fixtures_in_cache || 0}</div>
              <div className="text-xs text-muted-foreground">Fixtures cached</div>
            </div>
            <div className="p-4 rounded-lg bg-purple-500/10 border border-purple-500/30">
              <div className="text-2xl font-bold text-purple-400">{health?.predictions_in_cache || 0}</div>
              <div className="text-xs text-muted-foreground">Predictions cached</div>
            </div>
            <div className="p-4 rounded-lg bg-amber-500/10 border border-amber-500/30">
              <div className="text-2xl font-bold text-amber-400">
                {health?.timestamp ? new Date(health.timestamp).toLocaleTimeString() : "—"}
              </div>
              <div className="text-xs text-muted-foreground">Last check</div>
            </div>
          </div>

          {/* Data Sources */}
          <div className="rounded-lg bg-card border border-border overflow-hidden">
            <div className="p-4 border-b border-border">
              <h2 className="font-semibold flex items-center gap-2">
                <Database className="w-4 h-4 text-primary" />
                Data Sources
              </h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border text-left text-xs text-muted-foreground font-mono uppercase">
                    <th className="py-2.5 px-3">Source</th>
                    <th className="py-2.5 px-3">Status</th>
                  </tr>
                </thead>
                <tbody>
                  {health?.data_sources && Object.entries(health.data_sources).map(([source, available]) => (
                    <tr key={source} className="border-b border-border/50">
                      <td className="py-2 px-3 font-medium">{source}</td>
                      <td className="py-2 px-3">
                        <span className={`flex items-center gap-1 text-xs ${available ? "text-emerald-400" : "text-red-400"}`}>
                          <div className={`w-1.5 h-1.5 rounded-full ${available ? "bg-emerald-400" : "bg-red-400"}`} />
                          {available ? "Available" : "Unavailable"}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* AI Gateway */}
          <div className="grid md:grid-cols-2 gap-4">
            <div className="p-4 rounded-lg bg-card border border-border">
              <h2 className="font-semibold mb-3 flex items-center gap-2">
                <Zap className="w-4 h-4 text-amber-400" />
                AI Gateway
              </h2>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Configured</span>
                  <span className={health?.ai_gateway?.configured ? "text-emerald-400" : "text-red-400"}>
                    {health?.ai_gateway?.configured ? "Yes" : "No"}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Model Candidates</span>
                  <span className="font-mono">{health?.ai_gateway?.total_candidates || 0}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Models Loaded</span>
                  <span className={health?.models_loaded ? "text-emerald-400" : "text-slate-400"}>
                    {health?.models_loaded ? "Yes" : "No"}
                  </span>
                </div>
              </div>
            </div>

            <div className="p-4 rounded-lg bg-card border border-border">
              <h2 className="font-semibold mb-3">Platform Info</h2>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Version</span>
                  <span className="font-mono">{health?.version || "—"}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Last Update</span>
                  <span className="font-mono text-xs">
                    {health?.timestamp ? new Date(health.timestamp).toLocaleString() : "—"}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
