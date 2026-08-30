"""Football Intelligence - AI Gateway
Routes AI requests to best available OpenRouter model (free or paid).
Falls back automatically when a model is unavailable.
"""
import os
import time
import json
import asyncio
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
import httpx
from enum import Enum


class TaskType(str, Enum):
    FAST_ANALYSIS = "fast_analysis"
    DEEP_REASONING = "deep_reasoning"
    RESEARCH_SUMMARY = "research_summary"
    EXPLANATION = "explanation"


@dataclass
class ModelCandidate:
    id: str
    label: str
    cost_tier: str
    speed_tier: str
    strength: str
    enabled: bool = True
    last_success: Optional[str] = None
    last_failure: Optional[str] = None
    consecutive_failures: int = 0
    total_requests: int = 0
    total_tokens: int = 0
    total_errors: int = 0
    avg_latency_ms: float = 0.0


@dataclass
class AIRequest:
    task_type: TaskType
    system_prompt: str
    user_prompt: str
    fixture_context: Optional[Dict[str, Any]] = None
    max_tokens: int = 800
    temperature: float = 0.4
    require_json: bool = False


@dataclass
class AIResponse:
    success: bool
    content: str
    model_used: str
    provider: str
    latency_ms: float
    tokens_used: int
    cost_estimate: float
    task_type: TaskType
    timestamp: str
    error: Optional[str] = None
    fallback_chain: List[str] = field(default_factory=list)


class AIGateway:
    OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
    MODELS_URL = "https://openrouter.ai/api/v1/models"

    CANDIDATES_FREE = [
        ModelCandidate("minimax/minimax-m3:free", "minimax-m3-free", "free", "fast", "general"),
        ModelCandidate("meta-llama/llama-3.3-70b-instruct:free", "llama-3.3-70b", "free", "medium", "reasoning"),
        ModelCandidate("meta-llama/llama-3.1-8b-instruct:free", "llama-3.1-8b", "free", "fast", "fast_tasks"),
        ModelCandidate("qwen/qwen-2.5-72b-instruct:free", "qwen-72b", "free", "medium", "analysis"),
        ModelCandidate("google/gemini-2.0-flash-exp:free", "gemini-2-flash", "free", "fast", "general"),
    ]

    CANDIDATES_PAID = [
        ModelCandidate("openai/gpt-4o-mini", "gpt-4o-mini", "cheap", "fast", "general"),
        ModelCandidate("anthropic/claude-3.5-haiku", "claude-haiku", "cheap", "fast", "explanation"),
        ModelCandidate("openai/gpt-4o", "gpt-4o", "medium", "medium", "deep_reasoning"),
        ModelCandidate("anthropic/claude-3.5-sonnet", "claude-sonnet", "medium", "medium", "analysis"),
    ]

    TASK_ROUTING = {
        TaskType.FAST_ANALYSIS: ["minimax/minimax-m3:free", "meta-llama/llama-3.1-8b-instruct:free", "google/gemini-2.0-flash-exp:free", "openai/gpt-4o-mini"],
        TaskType.DEEP_REASONING: ["meta-llama/llama-3.3-70b-instruct:free", "qwen/qwen-2.5-72b-instruct:free", "openai/gpt-4o", "anthropic/claude-3.5-sonnet"],
        TaskType.RESEARCH_SUMMARY: ["meta-llama/llama-3.3-70b-instruct:free", "qwen/qwen-2.5-72b-instruct:free", "minimax/minimax-m3:free", "anthropic/claude-3.5-haiku"],
        TaskType.EXPLANATION: ["minimax/minimax-m3:free", "meta-llama/llama-3.3-70b-instruct:free", "anthropic/claude-3.5-haiku", "openai/gpt-4o-mini"],
    }

    def __init__(self, api_key: Optional[str] = None, prefer_paid: bool = False, request_timeout: float = 45.0):
        self.api_key = api_key or os.environ.get("OPENROUTER_API_KEY")
        if not self.api_key:
            raise ValueError("OPENROUTER_API_KEY is required")
        self.prefer_paid = prefer_paid
        self.timeout = request_timeout
        self.all_candidates = self.CANDIDATES_FREE + self.CANDIDATES_PAID
        self.candidate_map = {c.id: c for c in self.all_candidates}
        self.request_log: List[AIResponse] = []
        self.session_stats = {"total": 0, "success": 0, "fallbacks": 0, "total_tokens": 0, "total_cost": 0.0}

    def _headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://football-intelligence.local",
            "X-Title": "Football Intelligence Platform",
        }

    def _order_candidates(self, task_type: TaskType) -> List[ModelCandidate]:
        preferred_ids = self.TASK_ROUTING.get(task_type, [])
        ordered: List[ModelCandidate] = []
        for mid in preferred_ids:
            if mid in self.candidate_map and self.candidate_map[mid].enabled and self.candidate_map[mid].consecutive_failures < 3:
                ordered.append(self.candidate_map[mid])
        for c in self.all_candidates:
            if c not in ordered and c.enabled and c.consecutive_failures < 3:
                if self.prefer_paid and c.cost_tier == "free":
                    ordered.append(c)
                elif not self.prefer_paid and c.cost_tier in ("cheap", "medium"):
                    pass
                else:
                    ordered.append(c)
        return ordered

    def _build_payload(self, request: AIRequest, model_id: str) -> Dict[str, Any]:
        messages = [{"role": "system", "content": request.system_prompt}]
        if request.fixture_context:
            context_text = "FIXTURE CONTEXT (use only this data, do not invent):\n" + json.dumps(request.fixture_context, indent=2, default=str)
            messages.append({"role": "system", "content": context_text})
        messages.append({"role": "user", "content": request.user_prompt})
        payload = {
            "model": model_id,
            "messages": messages,
            "max_tokens": request.max_tokens,
            "temperature": request.temperature,
        }
        if request.require_json:
            payload["response_format"] = {"type": "json_object"}
        return payload

    async def _try_model(self, client: httpx.AsyncClient, request: AIRequest, candidate: ModelCandidate) -> AIResponse:
        start = time.time()
        payload = self._build_payload(request, candidate.id)
        try:
            resp = await client.post(self.OPENROUTER_URL, headers=self._headers(), json=payload, timeout=self.timeout)
            latency = (time.time() - start) * 1000
            if resp.status_code == 200:
                data = resp.json()
                content = data["choices"][0]["message"]["content"]
                usage = data.get("usage", {})
                tokens = usage.get("total_tokens", 0)
                provider = data.get("provider", "unknown")
                candidate.total_requests += 1
                candidate.total_tokens += tokens
                candidate.avg_latency_ms = (candidate.avg_latency_ms * (candidate.total_requests - 1) + latency) / candidate.total_requests
                candidate.last_success = datetime.utcnow().isoformat()
                candidate.consecutive_failures = 0
                return AIResponse(
                    success=True,
                    content=content,
                    model_used=candidate.id,
                    provider=provider,
                    latency_ms=latency,
                    tokens_used=tokens,
                    cost_estimate=0.0 if candidate.cost_tier == "free" else tokens * 0.0001,
                    task_type=request.task_type,
                    timestamp=datetime.utcnow().isoformat(),
                )
            else:
                err_text = resp.text[:300]
                candidate.total_errors += 1
                candidate.consecutive_failures += 1
                candidate.last_failure = datetime.utcnow().isoformat()
                return AIResponse(
                    success=False,
                    content="",
                    model_used=candidate.id,
                    provider="unknown",
                    latency_ms=latency,
                    tokens_used=0,
                    cost_estimate=0.0,
                    task_type=request.task_type,
                    timestamp=datetime.utcnow().isoformat(),
                    error=f"HTTP {resp.status_code}: {err_text}",
                )
        except Exception as e:
            latency = (time.time() - start) * 1000
            candidate.consecutive_failures += 1
            candidate.last_failure = datetime.utcnow().isoformat()
            return AIResponse(
                success=False,
                content="",
                model_used=candidate.id,
                provider="unknown",
                latency_ms=latency,
                tokens_used=0,
                cost_estimate=0.0,
                task_type=request.task_type,
                timestamp=datetime.utcnow().isoformat(),
                error=str(e),
            )

    async def complete(self, request: AIRequest) -> AIResponse:
        self.session_stats["total"] += 1
        ordered = self._order_candidates(request.task_type)
        if not ordered:
            return AIResponse(
                success=False, content="", model_used="none", provider="none", latency_ms=0, tokens_used=0,
                cost_estimate=0.0, task_type=request.task_type, timestamp=datetime.utcnow().isoformat(),
                error="No available models"
            )
        async with httpx.AsyncClient() as client:
            for idx, candidate in enumerate(ordered):
                result = await self._try_model(client, request, candidate)
                if result.success:
                    if idx > 0:
                        self.session_stats["fallbacks"] += 1
                        result.fallback_chain = [c.id for c in ordered[:idx]]
                    self.session_stats["success"] += 1
                    self.session_stats["total_tokens"] += result.tokens_used
                    self.session_stats["total_cost"] += result.cost_estimate
                    self.request_log.append(result)
                    return result
            last = result
            self.request_log.append(last)
            return last

    async def complete_many(self, requests: List[AIRequest]) -> List[AIResponse]:
        return await asyncio.gather(*(self.complete(r) for r in requests))

    def health(self) -> Dict[str, Any]:
        return {
            "api_key_configured": bool(self.api_key),
            "total_candidates": len(self.all_candidates),
            "enabled_candidates": sum(1 for c in self.all_candidates if c.enabled),
            "session_stats": self.session_stats,
            "models": [
                {
                    "id": c.id, "tier": c.cost_tier, "speed": c.speed_tier, "strength": c.strength,
                    "requests": c.total_requests, "errors": c.total_errors, "consec_failures": c.consecutive_failures,
                    "avg_latency_ms": round(c.avg_latency_ms, 1), "last_success": c.last_success, "last_failure": c.last_failure,
                }
                for c in self.all_candidates
            ],
        }


async def explain_prediction(gateway: AIGateway, fixture: Dict, prediction: Dict, market_context: Dict) -> AIResponse:
    system = """You are an analytical assistant for a football prediction platform.
Your role is to EXPLAIN structured model outputs in plain English. You must:
- Only reference data you are given in the context
- Never invent statistics, injuries, odds, or facts
- Never claim guaranteed wins or certainties
- Use cautious language: 'suggests', 'indicates', 'appears to'
- Return concise, structured analysis."""
    user = f"""Explain this prediction for a user who is evaluating it:

MARKET: {prediction.get('market')}
SELECTION: {prediction.get('selection')}
PROBABILITY: {prediction.get('probability', 0)*100:.1f}%
FAIR ODDS: {prediction.get('fair_odds', 0):.2f}
EDGE: {prediction.get('edge', 0)*100:+.1f} pp
MODEL AGREEMENT: {prediction.get('model_agreement', 'N/A')}/5
DATA QUALITY: {prediction.get('data_quality', 'N/A')}
CONFIDENCE: {prediction.get('confidence', 'N/A')}

Provide:
1. PLAIN ENGLISH SUMMARY (1-2 sentences)
2. KEY SUPPORTING FACTORS (bullet list, max 4, based only on supplied context)
3. KEY RISKS / UNCERTAINTIES (bullet list, max 3)
4. RECOMMENDED USER ACTION (qualified value, monitor, or pass)

Keep response under 250 words. No emojis. No fabricated stats."""
    req = AIRequest(
        task_type=TaskType.EXPLANATION,
        system_prompt=system,
        user_prompt=user,
        fixture_context={"fixture": fixture, "prediction": prediction, "market_context": market_context},
        max_tokens=600,
        temperature=0.3,
    )
    return await gateway.complete(req)


async def daily_summary(gateway: AIGateway, day_data: Dict) -> AIResponse:
    system = """You are an analytical summarizer for a football intelligence platform.
Summarize the day's analytical output factually. Never invent data. Highlight PASS calls when present."""
    user = f"""Summarize today's analytical run:

- Total fixtures: {day_data.get('total_fixtures', 0)}
- Confirmed: {day_data.get('confirmed', 0)}
- Unresolved: {day_data.get('unresolved', 0)}
- Insufficient data: {day_data.get('insufficient', 0)}
- Predictions generated: {day_data.get('predictions', 0)}
- High confidence signals: {day_data.get('high_confidence', 0)}
- Value opportunities: {day_data.get('value_opportunities', 0)}
- PASS selections: {day_data.get('pass_selections', 0)}
- Top market: {day_data.get('top_market', 'N/A')}

Provide 3 sections: OVERVIEW, STANDOUT SIGNALS, WATCH-OUTS. Max 200 words."""
    req = AIRequest(
        task_type=TaskType.RESEARCH_SUMMARY,
        system_prompt=system,
        user_prompt=user,
        max_tokens=500,
        temperature=0.3,
    )
    return await gateway.complete(req)
