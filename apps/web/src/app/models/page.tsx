"use client";

import { useQuery } from "@tanstack/react-query";
import { healthApi } from "@/lib/api";
import { Activity, Brain, Zap, TrendingUp } from "lucide-react";

export default function ModelsPage() {
  const { data: health } = useQuery({
    queryKey: ["ai-health"],
    queryFn: () => healthApi.get(),
    refetchInterval: 60000,
  });

  const models = [
    { id: "openrouter/anthropic/claude-3-haiku", name: "Claude Haiku", tier: "fast", speed: "fast", requests: 0, errors: 0 },
    { id: "openrouter/google/gemini-pro", name: "Gemini Pro", tier: "standard", speed: "medium", requests: 0, errors: 0 },
    { id: "openrouter/openai/gpt-3.5-turbo", name: "GPT-3.5", tier: "cheap", speed: "fast", requests: 0, errors: 0 },
    { id: "openrouter/mistralai/mixtral-8x7b", name: "Mixtral 8x7B", tier: "free", speed: "medium", requests: 0, errors: 0 },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight flex items-center gap-2">
          <Brain className="w-8 h-8 text-purple-400" />
          Prediction Models
        </h1>
        <p className="text-sm text-muted-foreground mt-1">
          Ensemble model architecture combining multiple AI providers
        </p>
      </div>

      {/* Model Grid */}
      <div className="grid md:grid-cols-2 gap-4">
        {models.map((model) => (
          <div key={model.id} className="p-5 rounded-lg bg-card border border-border">
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-semibold">{model.name}</h3>
              <span className={`text-xs px-2 py-0.5 rounded ${
                model.tier === "free" ? "bg-emerald-500/20 text-emerald-400" :
                model.tier === "cheap" ? "bg-blue-500/20 text-blue-400" :
                "bg-purple-500/20 text-purple-400"
              }`}>{model.tier}</span>
            </div>
            <div className="text-xs text-muted-foreground font-mono mb-3 truncate" title={model.id}>
              {model.id}
            </div>
            <div className="grid grid-cols-3 gap-2 text-center">
              <div className="p-2 rounded bg-slate-800/50">
                <div className="text-lg font-bold">{model.requests}</div>
                <div className="text-[10px] text-muted-foreground">Requests</div>
              </div>
              <div className="p-2 rounded bg-slate-800/50">
                <div className="text-lg font-bold">{model.errors}</div>
                <div className="text-[10px] text-muted-foreground">Errors</div>
              </div>
              <div className="p-2 rounded bg-slate-800/50">
                <div className="text-lg font-bold capitalize">{model.speed}</div>
                <div className="text-[10px] text-muted-foreground">Speed</div>
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Ensemble Strategy */}
      <div className="rounded-lg bg-card border border-border p-5">
        <h2 className="font-semibold mb-4 flex items-center gap-2">
          <TrendingUp className="w-5 h-5 text-emerald-400" />
          Ensemble Strategy
        </h2>
        <div className="space-y-3 text-sm">
          <div className="flex items-start gap-3">
            <div className="w-6 h-6 rounded-full bg-primary/20 text-primary flex items-center justify-center text-xs font-bold flex-shrink-0">1</div>
            <div>
              <p className="font-medium">Primary Model</p>
              <p className="text-muted-foreground">Claude 3 Haiku for fast analysis with high accuracy</p>
            </div>
          </div>
          <div className="flex items-start gap-3">
            <div className="w-6 h-6 rounded-full bg-primary/20 text-primary flex items-center justify-center text-xs font-bold flex-shrink-0">2</div>
            <div>
              <p className="font-medium">Validation Models</p>
              <p className="text-muted-foreground">GPT-3.5 and Gemini Pro for cross-validation</p>
            </div>
          </div>
          <div className="flex items-start gap-3">
            <div className="w-6 h-6 rounded-full bg-primary/20 text-primary flex items-center justify-center text-xs font-bold flex-shrink-0">3</div>
            <div>
              <p className="font-medium">Ensemble Voting</p>
              <p className="text-muted-foreground">Weighted average with model agreement scoring</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
