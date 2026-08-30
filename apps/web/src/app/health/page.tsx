"use client";

import { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { aiApi, healthApi } from "@/lib/api";
import { Activity, Send, Loader2, Zap, AlertCircle } from "lucide-react";

export default function AIMonitorPage() {
  const [prompt, setPrompt] = useState("");
  const [response, setResponse] = useState<any>(null);
  const [loading, setLoading] = useState(false);

  const { data: health } = useQuery({
    queryKey: ["ai-health"],
    queryFn: healthApi.getAi,
    refetchInterval: 30000,
  });

  const sendMessage = async () => {
    if (!prompt.trim()) return;
    setLoading(true);
    try {
      const r = await aiApi.chat(prompt, "fast_analysis");
      setResponse(r);
    } catch (e: any) {
      setResponse({ success: false, error: e.message });
    } finally {
      setLoading(false);
    }
  };

  const models = health?.models || [];
  const successful = models.filter((m) => m.requests > 0);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight flex items-center gap-3">
          <Activity className="w-8 h-8 text-primary" />
          AI Monitor
        </h1>
        <p className="text-sm text-muted-foreground mt-1">
          OpenRouter model health, routing status, and interactive AI chat
        </p>
      </div>

      {/* Health Overview */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="p-4 rounded-lg bg-emerald-500/10 border border-emerald-500/30">
          <div className="text-2xl font-bold text-emerald-400">{models.length}</div>
          <div className="text-xs text-muted-foreground">Models available</div>
        </div>
        <div className="p-4 rounded-lg bg-blue-500/10 border border-blue-500/30">
          <div className="text-2xl font-bold text-blue-400">{successful.length}</div>
          <div className="text-xs text-muted-foreground">Tested models</div>
        </div>
        <div className="p-4 rounded-lg bg-purple-500/10 border border-purple-500/30">
          <div className="text-2xl font-bold text-purple-400">
            {health?.session_stats?.total || 0}
          </div>
          <div className="text-xs text-muted-foreground">Total requests</div>
        </div>
        <div className="p-4 rounded-lg bg-amber-500/10 border border-amber-500/30">
          <div className="text-2xl font-bold text-amber-400">
            {health?.session_stats?.fallbacks || 0}
          </div>
          <div className="text-xs text-muted-foreground">Fallbacks used</div>
        </div>
      </div>

      {/* Model Health Table */}
      <div className="rounded-lg bg-card border border-border overflow-hidden">
        <div className="p-4 border-b border-border">
          <h2 className="font-semibold">Model Status</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border text-left text-xs text-muted-foreground font-mono uppercase">
                <th className="py-2.5 px-3">Model</th>
                <th className="py-2.5 px-3">Tier</th>
                <th className="py-2.5 px-3">Speed</th>
                <th className="py-2.5 px-3">Requests</th>
                <th className="py-2.5 px-3">Errors</th>
                <th className="py-2.5 px-3">Avg Latency</th>
                <th className="py-2.5 px-3">Status</th>
              </tr>
            </thead>
            <tbody>
              {models.map((m) => {
                const isHealthy = m.consec_failures < 3 && m.errors < m.requests;
                return (
                  <tr key={m.id} className="border-b border-border/50">
                    <td className="py-2 px-3 font-mono text-xs max-w-[200px] truncate" title={m.id}>
                      {m.id.split("/").pop() || m.id}
                    </td>
                    <td className="py-2 px-3">
                      <span className={`text-[10px] px-2 py-0.5 rounded ${
                        m.tier === "free" ? "bg-emerald-500/20 text-emerald-400" :
                        m.tier === "cheap" ? "bg-blue-500/20 text-blue-400" :
                        "bg-purple-500/20 text-purple-400"
                      }`}>{m.tier}</span>
                    </td>
                    <td className="py-2 px-3 text-xs text-muted-foreground capitalize">{m.speed}</td>
                    <td className="py-2 px-3 font-mono">{m.requests}</td>
                    <td className={`py-2 px-3 font-mono ${m.errors > 0 ? "text-red-400" : ""}`}>{m.errors}</td>
                    <td className="py-2 px-3 font-mono text-xs">
                      {m.avg_latency_ms > 0 ? `${m.avg_latency_ms.toFixed(0)}ms` : "—"}
                    </td>
                    <td className="py-2 px-3">
                      {isHealthy ? (
                        <span className="flex items-center gap-1 text-xs text-emerald-400">
                          <div className="w-1.5 h-1.5 rounded-full bg-emerald-400" /> OK
                        </span>
                      ) : (
                        <span className="flex items-center gap-1 text-xs text-red-400">
                          <AlertCircle className="w-3 h-3" />
                          {m.consec_failures >= 3 ? "QUOTA" : "ERROR"}
                        </span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Chat Interface */}
      <div className="rounded-lg bg-card border border-border">
        <div className="p-4 border-b border-border">
          <h2 className="font-semibold flex items-center gap-2">
            <Zap className="w-4 h-4 text-primary" />
            AI Chat
          </h2>
        </div>
        <div className="p-4 space-y-4">
          {response && (
            <div className="p-4 rounded-lg bg-secondary border border-border">
              <div className="flex items-center justify-between mb-2">
                <div className="text-xs font-mono text-muted-foreground">
                  {response.model && `Model: ${response.model.split("/").pop()}`}
                  {response.provider && ` • Provider: ${response.provider}`}
                  {response.latency_ms && ` • ${response.latency_ms}ms`}
                  {response.tokens && ` • ${response.tokens} tokens`}
                </div>
              </div>
              <div className="text-sm whitespace-pre-wrap leading-relaxed">
                {response.success ? response.content : (
                  <span className="text-red-400">Error: {response.error}</span>
                )}
              </div>
            </div>
          )}
          <div className="flex gap-3">
            <input
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && sendMessage()}
              placeholder="Ask about betting strategy, model explanations, or football analysis..."
              className="flex-1 px-3 py-2 rounded-md bg-background border border-border text-sm focus:outline-none focus:border-primary"
            />
            <button
              onClick={sendMessage}
              disabled={loading}
              className="flex items-center gap-2 px-4 py-2 rounded-md bg-primary text-primary-foreground font-medium hover:bg-primary/90 transition-colors disabled:opacity-50"
            >
              {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Send className="w-4 h-4" />}
              Send
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
