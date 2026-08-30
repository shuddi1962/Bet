// AI Gateway - OpenRouter Integration for Next.js
// Routes to best available free/paid model with automatic fallback.

import type { TaskType } from "./types";

interface ModelCandidate {
  id: string;
  label: string;
  costTier: "free" | "cheap" | "medium";
  speedTier: "fast" | "medium";
  strength: string;
  enabled: boolean;
  consecutiveFailures: number;
  totalRequests: number;
  totalTokens: number;
  totalErrors: number;
  avgLatencyMs: number;
  lastSuccess: string | null;
  lastFailure: string | null;
}

interface AIResponse {
  success: boolean;
  content: string;
  modelUsed: string;
  provider: string;
  latencyMs: number;
  tokensUsed: number;
  costEstimate: number;
  taskType: TaskType;
  timestamp: string;
  error?: string;
  fallbackChain: string[];
}

interface SessionStats {
  total: number;
  success: number;
  fallbacks: number;
  totalTokens: number;
  totalCost: number;
}

const OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions";

const CANDIDATES_FREE: ModelCandidate[] = [
  { id: "minimax/minimax-m3:free", label: "minimax-m3-free", costTier: "free", speedTier: "fast", strength: "general", enabled: true, consecutiveFailures: 0, totalRequests: 0, totalTokens: 0, totalErrors: 0, avgLatencyMs: 0, lastSuccess: null, lastFailure: null },
  { id: "minimax/minimax-m2.7:free", label: "minimax-m2.7", costTier: "free", speedTier: "fast", strength: "fast_tasks", enabled: true, consecutiveFailures: 0, totalRequests: 0, totalTokens: 0, totalErrors: 0, avgLatencyMs: 0, lastSuccess: null, lastFailure: null },
  { id: "nvidia/nemotron-3.5-lightning:free", label: "nemotron-lightning", costTier: "free", speedTier: "fast", strength: "general", enabled: true, consecutiveFailures: 0, totalRequests: 0, totalTokens: 0, totalErrors: 0, avgLatencyMs: 0, lastSuccess: null, lastFailure: null },
  { id: "google/gemma-4-26b-a4b-it:free", label: "gemma-4-26b", costTier: "free", speedTier: "medium", strength: "reasoning", enabled: true, consecutiveFailures: 0, totalRequests: 0, totalTokens: 0, totalErrors: 0, avgLatencyMs: 0, lastSuccess: null, lastFailure: null },
  { id: "nvidia/nemotron-3-super-120b-a12b:free", label: "nemotron-super", costTier: "free", speedTier: "medium", strength: "analysis", enabled: true, consecutiveFailures: 0, totalRequests: 0, totalTokens: 0, totalErrors: 0, avgLatencyMs: 0, lastSuccess: null, lastFailure: null },
  { id: "poolside/laguna-s-2.1:free", label: "laguna-s", costTier: "free", speedTier: "fast", strength: "fast_tasks", enabled: true, consecutiveFailures: 0, totalRequests: 0, totalTokens: 0, totalErrors: 0, avgLatencyMs: 0, lastSuccess: null, lastFailure: null },
];

const CANDIDATES_PAID: ModelCandidate[] = [
  { id: "openai/gpt-4o-mini", label: "gpt-4o-mini", costTier: "cheap", speedTier: "fast", strength: "general", enabled: true, consecutiveFailures: 0, totalRequests: 0, totalTokens: 0, totalErrors: 0, avgLatencyMs: 0, lastSuccess: null, lastFailure: null },
  { id: "anthropic/claude-3.5-haiku", label: "claude-haiku", costTier: "cheap", speedTier: "fast", strength: "explanation", enabled: true, consecutiveFailures: 0, totalRequests: 0, totalTokens: 0, totalErrors: 0, avgLatencyMs: 0, lastSuccess: null, lastFailure: null },
];

const TASK_ROUTING: Record<TaskType, string[]> = {
  fast_analysis: ["minimax/minimax-m3:free", "nvidia/nemotron-3.5-lightning:free", "minimax/minimax-m2.7:free", "openai/gpt-4o-mini"],
  deep_reasoning: ["nvidia/nemotron-3-super-120b-a12b:free", "google/gemma-4-26b-a4b-it:free", "openai/gpt-4o-mini"],
  research_summary: ["nvidia/nemotron-3-super-120b-a12b:free", "google/gemma-4-26b-a4b-it:free", "minimax/minimax-m3:free"],
  explanation: ["minimax/minimax-m3:free", "nvidia/nemotron-3-super-120b-a12b:free", "anthropic/claude-3.5-haiku"],
};

export class AIGateway {
  private apiKey: string;
  private preferPaid: boolean;
  private timeout: number;
  private allCandidates: ModelCandidate[];
  private candidateMap: Map<string, ModelCandidate>;
  private requestLog: AIResponse[];
  private sessionStats: SessionStats;

  constructor(apiKey: string, preferPaid = false, timeout = 45) {
    this.apiKey = apiKey;
    this.preferPaid = preferPaid;
    this.timeout = timeout;
    this.allCandidates = [...CANDIDATES_FREE, ...CANDIDATES_PAID];
    this.candidateMap = new Map(this.allCandidates.map(c => [c.id, c]));
    this.requestLog = [];
    this.sessionStats = { total: 0, success: 0, fallbacks: 0, totalTokens: 0, totalCost: 0 };
  }

  private orderCandidates(taskType: TaskType): ModelCandidate[] {
    const preferredIds = TASK_ROUTING[taskType] || [];
    const ordered: ModelCandidate[] = [];
    
    for (const mid of preferredIds) {
      const candidate = this.candidateMap.get(mid);
      if (candidate && candidate.enabled && candidate.consecutiveFailures < 3) {
        ordered.push(candidate);
      }
    }
    
    for (const c of this.allCandidates) {
      if (!ordered.includes(c) && c.enabled && c.consecutiveFailures < 3) {
        if (this.preferPaid && c.costTier === "free") continue;
        if (!this.preferPaid && c.costTier !== "free") continue;
        ordered.push(c);
      }
    }
    
    return ordered;
  }

  private buildPayload(systemPrompt: string, userPrompt: string, modelId: string, maxTokens: number, temperature: number, context?: Record<string, unknown>) {
    const messages: Array<{ role: string; content: string }> = [{ role: "system", content: systemPrompt }];
    
    if (context) {
      messages.push({ role: "system", content: "FIXTURE CONTEXT (use only this data, do not invent):\n" + JSON.stringify(context, null, 2) });
    }
    
    messages.push({ role: "user", content: userPrompt });
    
    return { model: modelId, messages, max_tokens: maxTokens, temperature };
  }

  async complete(
    systemPrompt: string,
    userPrompt: string,
    taskType: TaskType,
    maxTokens = 800,
    temperature = 0.4,
    context?: Record<string, unknown>
  ): Promise<AIResponse> {
    this.sessionStats.total++;
    const ordered = this.orderCandidates(taskType);
    
    if (ordered.length === 0) {
      return { success: false, content: "", modelUsed: "none", provider: "none", latencyMs: 0, tokensUsed: 0, costEstimate: 0, taskType, timestamp: new Date().toISOString(), error: "No available models", fallbackChain: [] };
    }

    for (let idx = 0; idx < ordered.length; idx++) {
      const candidate = ordered[idx];
      const start = Date.now();
      
      try {
        const payload = this.buildPayload(systemPrompt, userPrompt, candidate.id, maxTokens, temperature, context);
        
        const response = await fetch(OPENROUTER_URL, {
          method: "POST",
          headers: {
            "Authorization": `Bearer ${this.apiKey}`,
            "Content-Type": "application/json",
            "HTTP-Referer": "https://football-intelligence.local",
            "X-Title": "Football Intelligence Platform",
          },
          body: JSON.stringify(payload),
          signal: AbortSignal.timeout(this.timeout * 1000),
        });

        const latency = Date.now() - start;

        if (response.ok) {
          const data = await response.json();
          const content = data.choices?.[0]?.message?.content || "";
          const usage = data.usage || {};
          const tokens = usage.total_tokens || 0;
          const provider = data.provider || "unknown";

          candidate.totalRequests++;
          candidate.totalTokens += tokens;
          candidate.avgLatencyMs = (candidate.avgLatencyMs * (candidate.totalRequests - 1) + latency) / candidate.totalRequests;
          candidate.lastSuccess = new Date().toISOString();
          candidate.consecutiveFailures = 0;

          const result: AIResponse = {
            success: true,
            content,
            modelUsed: candidate.id,
            provider,
            latencyMs: latency,
            tokensUsed: tokens,
            costEstimate: candidate.costTier === "free" ? 0 : tokens * 0.0001,
            taskType,
            timestamp: new Date().toISOString(),
            fallbackChain: idx > 0 ? ordered.slice(0, idx).map(c => c.id) : [],
          };

          if (idx > 0) this.sessionStats.fallbacks++;
          this.sessionStats.success++;
          this.sessionStats.totalTokens += tokens;
          this.sessionStats.totalCost += result.costEstimate;
          this.requestLog.push(result);
          
          return result;
        } else {
          const errText = await response.text().catch(() => "");
          candidate.totalErrors++;
          candidate.consecutiveFailures++;
          candidate.lastFailure = new Date().toISOString();
          
          if (response.status === 429 || response.status === 503) {
            continue; // Try next model
          }
          
          return {
            success: false,
            content: "",
            modelUsed: candidate.id,
            provider: "unknown",
            latencyMs: latency,
            tokensUsed: 0,
            costEstimate: 0,
            taskType,
            timestamp: new Date().toISOString(),
            error: `HTTP ${response.status}: ${errText.slice(0, 200)}`,
            fallbackChain: [],
          };
        }
      } catch (error) {
        const latency = Date.now() - start;
        candidate.consecutiveFailures++;
        candidate.lastFailure = new Date().toISOString();
        candidate.totalErrors++;
        
        const errorMessage = error instanceof Error ? error.message : "Unknown error";
        
        if (errorMessage.includes("timeout") || errorMessage.includes("aborted")) {
          continue; // Try next model
        }
        
        return {
          success: false,
          content: "",
          modelUsed: candidate.id,
          provider: "unknown",
          latencyMs: latency,
          tokensUsed: 0,
          costEstimate: 0,
          taskType,
          timestamp: new Date().toISOString(),
          error: errorMessage,
          fallbackChain: [],
        };
      }
    }

    const lastResult: AIResponse = {
      success: false,
      content: "",
      modelUsed: "none",
      provider: "none",
      latencyMs: 0,
      tokensUsed: 0,
      costEstimate: 0,
      taskType,
      timestamp: new Date().toISOString(),
      error: "All models failed",
      fallbackChain: ordered.map(c => c.id),
    };
    
    this.requestLog.push(lastResult);
    return lastResult;
  }

  health() {
    return {
      apiKeyConfigured: !!this.apiKey,
      totalCandidates: this.allCandidates.length,
      enabledCandidates: this.allCandidates.filter(c => c.enabled).length,
      sessionStats: this.sessionStats,
      models: this.allCandidates.map(c => ({
        id: c.id,
        tier: c.costTier,
        speed: c.speedTier,
        strength: c.strength,
        requests: c.totalRequests,
        errors: c.totalErrors,
        consecFailures: c.consecutiveFailures,
        avgLatencyMs: Math.round(c.avgLatencyMs),
        lastSuccess: c.lastSuccess,
        lastFailure: c.lastFailure,
      })),
    };
  }
}

// Singleton instance
let gatewayInstance: AIGateway | null = null;

export function getAIGateway(apiKey: string): AIGateway {
  if (!gatewayInstance || gatewayInstance["apiKey"] !== apiKey) {
    gatewayInstance = new AIGateway(apiKey, false);
  }
  return gatewayInstance;
}

// Pre-built prompts
export async function explainPrediction(
  gateway: AIGateway,
  fixture: Record<string, unknown>,
  prediction: Record<string, unknown>,
  marketContext: Record<string, unknown>
): Promise<AIResponse> {
  const system = `You are an analytical assistant for a football prediction platform.
Your role is to EXPLAIN structured model outputs in plain English. You must:
- Only reference data you are given in the context
- Never invent statistics, injuries, odds, or facts
- Never claim guaranteed wins or certainties
- Use cautious language: 'suggests', 'indicates', 'appears to'
- Return concise, structured analysis.`;

  const user = `Explain this prediction for a user who is evaluating it:

MARKET: ${prediction.market}
SELECTION: ${prediction.selection}
PROBABILITY: ${Number(prediction.probability) * 100 || 0}%
FAIR ODDS: ${prediction.fair_odds || 0}
EDGE: ${Number(prediction.edge || 0) * 100}%
MODEL AGREEMENT: ${prediction.model_agreement || "N/A"}/5
DATA QUALITY: ${prediction.data_quality || "N/A"}
CONFIDENCE: ${prediction.confidence || "N/A"}

Provide:
1. PLAIN ENGLISH SUMMARY (1-2 sentences)
2. KEY SUPPORTING FACTORS (bullet list, max 4, based only on supplied context)
3. KEY RISKS / UNCERTAINTIES (bullet list, max 3)
4. RECOMMENDED USER ACTION (qualified value, monitor, or pass)

Keep response under 250 words. No emojis. No fabricated stats.`;

  return gateway.complete(system, user, "explanation", 600, 0.3, { fixture, prediction, market_context: marketContext });
}

export async function dailySummary(gateway: AIGateway, dayData: Record<string, unknown>): Promise<AIResponse> {
  const system = `You are an analytical summarizer for a football intelligence platform.
Summarize the day's analytical output factually. Never invent data. Highlight PASS calls when present.`;

  const user = `Summarize today's analytical run:

- Total fixtures: ${dayData.total_fixtures || 0}
- Confirmed: ${dayData.confirmed || 0}
- Unresolved: ${dayData.unresolved || 0}
- Insufficient data: ${dayData.insufficient || 0}
- Predictions generated: ${dayData.predictions || 0}
- High confidence signals: ${dayData.high_confidence || 0}
- Value opportunities: ${dayData.value_opportunities || 0}
- PASS selections: ${dayData.pass_selections || 0}
- Top market: ${dayData.top_market || "N/A"}

Provide 3 sections: OVERVIEW, STANDOUT SIGNALS, WATCH-OUTS. Max 200 words.`;

  return gateway.complete(system, user, "research_summary", 500, 0.3);
}
