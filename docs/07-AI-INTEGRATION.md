# 07 - AI Integration Specification

## Document Info
- **Version**: 1.0
- **Date**: 2026-08-29
- **Status**: APPROVED

---

## 1. AI Gateway Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              AI GATEWAY                                      │
│                                                                              │
│  REQUEST                                                    RESPONSE        │
│  ───────                                                    ────────        │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                      CONTEXT BUILDER                                  │   │
│  │                                                                       │   │
│  │  Fixture Data ──┐                                                    │   │
│  │  Probabilities ─┼──▶ Structured Context ──▶ Prompt Builder           │   │
│  │  Features ─────┤                          │                          │   │
│  │  Odds ─────────┤                          ▼                          │   │
│  │  News ─────────┘                    ┌─────────┐                     │   │
│  └─────────────────────────────────────▶│  ROUTER │                     │   │
│                                          └────┬────┘                     │   │
│                                               │                           │   │
│          ┌────────────────────────────────────┼───────────────────────┐   │
│          │                    PROVIDER SELECTION                      │   │
│          │                                                         │   │
│          ▼                                                         ▼   │
│  ┌─────────────────┐                                   ┌─────────────────┐│
│  │  OpenCode      │                                   │ Local Fallback  ││
│  │  (Primary)     │                                   │ (Rule-based)    ││
│  │                │                                   │                 ││
│  │ Model: free    │                                   │ No API needed  ││
│  │ Quota: varies  │                                   │ Always available││
│  │ Cost: free     │                                   │                 ││
│  └────────┬───────┘                                   └────────┬────────┘│
│           │                                                   │          │
│           └───────────────────┬─────────────────────────────────┘          │
│                               ▼                                              │
│                      ┌─────────────────┐                                    │
│                      │   RESPONSE      │                                    │
│                      │   VALIDATOR     │                                    │
│                      └────────┬────────┘                                    │
│                               │                                              │
│                               ▼                                              │
│                      ┌─────────────────┐                                    │
│                      │   CACHE         │                                    │
│                      │   (Optional)    │                                    │
│                      └─────────────────┘                                    │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Provider Interface

### 2.1 Base Interface

```python
class AIProvider(ABC):
    name: str = "base"
    supports_streaming: bool = False
    max_tokens: int = 2000

    @abstractmethod
    async def analyze(
        self,
        prompt: str,
        context: dict
    ) -> AIResponse:
        """
        Generate analysis from prompt and structured context.
        """
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Check provider availability."""
        pass

    async def usage(self) -> dict:
        """Return usage statistics."""
        return {"requests": 0, "tokens": 0, "errors": 0}


@dataclass
class AIResponse:
    success: bool
    content: str
    provider: str
    model: str
    tokens_used: int = 0
    cost: float = 0.0
    latency_ms: int = 0
    error: Optional[str] = None
    timestamp: datetime = None
```

### 2.2 OpenCode Provider

```python
class OpenCodeProvider(AIProvider):
    name = "opencode"
    model = "openrouter/free"

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://openrouter.ai/api/v1"
        self.request_count = 0
        self.error_count = 0
        self.tokens_used = 0

    async def analyze(self, prompt: str, context: dict) -> AIResponse:
        start_time = time.time()

        # Build messages
        messages = [
            {
                "role": "system",
                "content": self._build_system_prompt()
            },
            {
                "role": "user",
                "content": self._build_user_prompt(prompt, context)
            }
        ]

        try:
            async with httpx.AsyncClient(timeout=60) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": self.model,
                        "messages": messages,
                        "max_tokens": self.max_tokens,
                        "temperature": 0.3,  # Low temp for factual analysis
                    }
                )

                if response.status_code == 200:
                    data = response.json()
                    content = data["choices"][0]["message"]["content"]
                    tokens = data.get("usage", {}).get("total_tokens", 0)

                    self.request_count += 1
                    self.tokens_used += tokens

                    return AIResponse(
                        success=True,
                        content=content,
                        provider=self.name,
                        model=self.model,
                        tokens_used=tokens,
                        latency_ms=int((time.time() - start_time) * 1000)
                    )
                else:
                    self.error_count += 1
                    return AIResponse(
                        success=False,
                        content="",
                        provider=self.name,
                        model=self.model,
                        error=f"HTTP {response.status_code}: {response.text}"
                    )

        except Exception as e:
            self.error_count += 1
            return AIResponse(
                success=False,
                content="",
                provider=self.name,
                model=self.model,
                error=str(e)
            )
```

---

## 3. Context Building

### 3.1 Match Analysis Context

```python
def build_match_context(
    fixture: dict,
    predictions: dict,
    features: dict,
    odds: dict = None,
    news: dict = None,
    h2h: dict = None
) -> dict:
    """
    Build structured context for AI analysis.
    """
    context = {
        "fixture": {
            "id": fixture["id"],
            "home_team": fixture["home_team"],
            "away_team": fixture["away_team"],
            "competition": fixture["competition"],
            "kickoff": fixture["kickoff_utc"],
            "venue": fixture.get("venue"),
            "matchday": fixture.get("matchday")
        },

        "predictions": {
            "1x2": {
                "home": predictions.get("home_win", 0) * 100,
                "draw": predictions.get("draw", 0) * 100,
                "away": predictions.get("away_win", 0) * 100
            },
            "btts": {
                "yes": predictions.get("btts_yes", 0) * 100,
                "no": predictions.get("btts_no", 0) * 100
            },
            "goals": {
                "over_2_5": predictions.get("over_2_5", 0) * 100,
                "under_2_5": predictions.get("under_2_5", 0) * 100
            }
        },

        "model_agreement": {
            "models_used": predictions.get("models", {}).keys(),
            "avg_prediction": predictions.get("ensemble", 0) * 100,
            "disagreement_detected": predictions.get("disagreement", {}).get("detected", False),
            "max_difference": predictions.get("disagreement", {}).get("max_diff", 0) * 100
        },

        "features": {
            "home_form": features.get("home_form_points"),
            "away_form": features.get("away_form_points"),
            "elo_difference": features.get("elo_diff"),
            "home_xg_avg": features.get("home_xg_avg"),
            "away_xg_avg": features.get("away_xg_avg"),
            "rest_days_diff": features.get("rest_days_diff")
        },

        "data_quality": {
            "overall_score": features.get("data_quality_score"),
            "sample_size": features.get("sample_size"),
            "freshness": features.get("data_freshness_score")
        }
    }

    if odds:
        context["odds"] = {
            "market_odds": odds.get("available"),
            "fair_odds": odds.get("fair"),
            "edge": odds.get("edge"),
            "has_value": odds.get("has_value")
        }

    if news:
        context["events"] = {
            "manager_changes": news.get("manager_changes", []),
            "injuries": news.get("injuries", []),
            "suspensions": news.get("suspensions", [])
        }

    if h2h:
        context["head_to_head"] = {
            "total": h2h.get("total"),
            "home_wins": h2h.get("home_wins"),
            "draws": h2h.get("draws"),
            "away_wins": h2h.get("away_wins"),
            "recent_results": h2h.get("recent", [])[:5]
        }

    return context
```

### 3.2 System Prompt

```python
SYSTEM_PROMPT = """You are a football analysis assistant for the Football Intelligence Platform.

CRITICAL RULES:
1. ONLY use data provided in the context - NEVER invent statistics
2. When data is missing, say "Unknown" - do not guess
3. Explain probabilities, do not predict winners with certainty
4. Highlight uncertainty and limitations
5. Compare model vs market when odds data available
6. Cite specific data points from the context
7. Flag anomalies or unusual patterns when detected

RESPONSE FORMAT:
- Be concise but thorough
- Use bullet points for key observations
- Include specific numbers from context
- End with a summary and confidence assessment

Your analysis should help users understand WHY the model made its predictions, not just what the predictions are.
"""
```

---

## 4. AI Use Cases

### 4.1 Match Explanation

```python
async def explain_match(fixture_id: int) -> str:
    """
    Generate match analysis explanation.
    """
    # Fetch data
    fixture = get_fixture(fixture_id)
    predictions = get_predictions(fixture_id)
    features = get_features(fixture_id)
    odds = get_odds(fixture_id)

    # Build context
    context = build_match_context(fixture, predictions, features, odds)

    # Generate analysis
    prompt = "Explain the key factors driving this match prediction."

    response = await router.analyze(prompt, context)

    return response.content
```

### 4.2 Probability Change Analysis

```python
async def explain_probability_change(
    fixture_id: int,
    old_prob: float,
    new_prob: float
) -> str:
    """
    Explain why probability changed.
    """
    snapshots = get_prediction_snapshots(fixture_id)
    lineup = get_confirmed_lineup(fixture_id)
    events = get_recent_events(fixture_id)

    context = {
        "fixture_id": fixture_id,
        "probability_change": {
            "previous": old_prob * 100,
            "current": new_prob * 100,
            "change": (new_prob - old_prob) * 100
        },
        "lineup": {
            "confirmed": lineup.get("confirmed", False),
            "changes_from_expected": lineup.get("changes", [])
        },
        "events": events,
        "snapshots": snapshots[-5:]  # Last 5 snapshots
    }

    prompt = "Explain why the prediction probability changed."

    return await router.analyze(prompt, context)
```

### 4.3 Daily Intelligence Briefing

```python
async def generate_daily_briefing(date: str) -> dict:
    """
    Generate daily intelligence briefing.
    """
    fixtures = get_fixtures_for_date(date)
    predictions = get_all_predictions_for_date(date)
    model_performance = get_today_model_performance()

    context = {
        "date": date,
        "fixtures_summary": {
            "total": len(fixtures),
            "by_tier": count_by_tier(fixtures),
            "premium_leagues": identify_premium_leagues(fixtures)
        },
        "predictions_summary": {
            "total": len(predictions),
            "high_confidence": count_high_confidence(predictions),
            "value_opportunities": count_value(predictions),
            "pass_decisions": count_pass(predictions)
        },
        "top_signals": get_top_signals(predictions, limit=10),
        "model_performance": model_performance,
        "data_quality_issues": identify_quality_issues(predictions)
    }

    prompt = "Summarize today's football intelligence highlights."

    briefing = await router.analyze(prompt, context)

    return {
        "date": date,
        "summary": briefing.content,
        "context": context
    }
```

---

## 5. Router Logic

### 5.1 Provider Selection

```python
class AIRouter:
    def __init__(self):
        self.providers = []
        self.fallback_provider = LocalFallbackProvider()
        self._initialize_providers()

    async def analyze(self, prompt: str, context: dict) -> AIResponse:
        """
        Try providers in order until success.
        """
        for provider in self.providers:
            try:
                # Check quota
                if self._check_quota(provider):
                    response = await provider.analyze(prompt, context)
                    if response.success:
                        return response
                else:
                    self.logger.warning(f"Provider {provider.name} quota exceeded")
            except Exception as e:
                self.logger.error(f"Provider {provider.name} error: {e}")

        # Fallback to rule-based
        return await self.fallback_provider.analyze(prompt, context)

    def _check_quota(self, provider: AIProvider) -> bool:
        """Check if provider has remaining quota."""
        if not hasattr(provider, 'quota'):
            return True

        usage = provider.usage()
        remaining = provider.quota.get("remaining", float('inf'))
        return remaining > 0
```

---

## 6. Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-08-29 | System | Initial specification |

---

## 7. Related Documents

- [01-MASTER-ARCHITECTURE.md](01-MASTER-ARCHITECTURE.md)
- [04-PREDICTION-ENGINE-SPEC.md](04-PREDICTION-ENGINE-SPEC.md)
