"""
AI Gateway

Provider-agnostic interface for AI services.
Supports OpenCode and other free-tier providers.
"""
from abc import ABC, abstractmethod
from typing import Dict, Optional, List
from dataclasses import dataclass
from datetime import datetime
import asyncio
import logging
import httpx
import os

logger = logging.getLogger(__name__)


@dataclass
class AIResponse:
    success: bool
    content: str
    provider: str
    model: str
    tokens_used: int = 0
    cost: float = 0.0
    error: Optional[str] = None
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()


class AIProvider(ABC):
    """Abstract AI provider interface"""

    name: str = "base"

    @abstractmethod
    async def analyze(self, prompt: str, context: Dict) -> AIResponse:
        """Generate analysis from prompt and context"""
        pass

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if provider is available"""
        pass

    async def usage(self) -> Dict:
        """Return usage statistics"""
        return {"requests": 0, "tokens": 0, "errors": 0}


class OpenCodeProvider(AIProvider):
    """OpenCode / OpenRouter free-tier provider"""

    def __init__(self, api_key: str, model: str = "openrouter/free"):
        self.api_key = api_key
        self.model = model
        self.base_url = "https://openrouter.ai/api/v1"
        self.request_count = 0
        self.error_count = 0
        self.tokens_used = 0
        self.logger = logging.getLogger(f"ai.{self.name}")

    @property
    def name(self) -> str:
        return "opencode"

    async def health_check(self) -> bool:
        if not self.api_key:
            return False
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                response = await client.get(
                    f"{self.base_url}/models",
                    headers={"Authorization": f"Bearer {self.api_key}"}
                )
                return response.status_code == 200
        except Exception as e:
            self.logger.error(f"Health check failed: {e}")
            return False

    async def analyze(self, prompt: str, context: Dict) -> AIResponse:
        if not self.api_key:
            return AIResponse(
                success=False,
                content="",
                provider=self.name,
                model=self.model,
                error="API key not configured"
            )

        system_prompt = self._build_system_prompt(context)
        user_prompt = self._build_user_prompt(prompt, context)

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
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        "max_tokens": 2000,
                        "temperature": 0.3,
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
                    )
                else:
                    self.error_count += 1
                    return AIResponse(
                        success=False,
                        content="",
                        provider=self.name,
                        model=self.model,
                        error=f"HTTP {response.status_code}"
                    )

        except Exception as e:
            self.error_count += 1
            self.logger.error(f"Analysis failed: {e}")
            return AIResponse(
                success=False,
                content="",
                provider=self.name,
                model=self.model,
                error=str(e)
            )

    def _build_system_prompt(self, context: Dict) -> str:
        return """You are a football analysis assistant. You MUST:
1. Only use the structured data provided to you
2. Never invent statistics, scores, or facts
3. State "Unknown" when data is missing
4. Be honest about uncertainty
5. Not predict winners directly - explain probabilities and value
6. Cite which data you used in your analysis"""

    def _build_user_prompt(self, prompt: str, context: Dict) -> str:
        parts = [f"Question: {prompt}\n\nAvailable Data:"]
        for key, value in context.items():
            if isinstance(value, dict):
                parts.append(f"\n{key}:")
                for k, v in value.items():
                    parts.append(f"  - {k}: {v}")
            else:
                parts.append(f"\n{key}: {value}")
        parts.append("\nProvide analysis based ONLY on the data above.")
        return "\n".join(parts)

    async def usage(self) -> Dict:
        return {
            "requests": self.request_count,
            "tokens": self.tokens_used,
            "errors": self.error_count,
        }


class LocalFallbackProvider(AIProvider):
    """Fallback provider that uses no AI - returns structured summary"""

    name = "local_fallback"

    async def health_check(self) -> bool:
        return True

    async def analyze(self, prompt: str, context: Dict) -> AIResponse:
        summary = self._generate_structured_summary(context)
        return AIResponse(
            success=True,
            content=summary,
            provider=self.name,
            model="rule_based",
        )

    def _generate_structured_summary(self, context: Dict) -> str:
        lines = ["Match Analysis (Statistical):\n"]
        if "probabilities" in context:
            probs = context["probabilities"]
            if isinstance(probs, dict):
                lines.append("Probabilities:")
                for k, v in probs.items():
                    lines.append(f"  {k}: {v}")
        if "features" in context:
            lines.append("\nKey features:")
            for k, v in list(context["features"].items())[:5]:
                lines.append(f"  {k}: {v}")
        lines.append("\nNote: AI analysis unavailable. Using statistical summary.")
        return "\n".join(lines)

    async def usage(self) -> Dict:
        return {"requests": 0, "tokens": 0, "errors": 0}


class AIRouter:
    """Routes AI requests with fallback support"""

    def __init__(self):
        self.providers: List[AIProvider] = []
        self.logger = logging.getLogger("ai.router")
        self._initialize_providers()

    def _initialize_providers(self):
        api_key = os.getenv("OPENCODE_API_KEY", "")
        if api_key:
            self.providers.append(OpenCodeProvider(api_key=api_key))
            self.logger.info("OpenCode provider initialized")
        else:
            self.logger.warning("OPENCODE_API_KEY not set - AI features limited")

        self.providers.append(LocalFallbackProvider())
        self.logger.info(f"Loaded {len(self.providers)} AI providers")

    async def analyze(self, prompt: str, context: Dict) -> AIResponse:
        """Try each provider in order until one succeeds"""
        for provider in self.providers:
            try:
                self.logger.info(f"Trying provider: {provider.name}")
                response = await provider.analyze(prompt, context)
                if response.success:
                    return response
                else:
                    self.logger.warning(f"Provider {provider.name} failed: {response.error}")
            except Exception as e:
                self.logger.error(f"Provider {provider.name} error: {e}")

        return AIResponse(
            success=False,
            content="All AI providers unavailable",
            provider="none",
            model="none",
            error="No provider succeeded"
        )

    async def health_check(self) -> Dict[str, bool]:
        """Check health of all providers"""
        results = {}
        for provider in self.providers:
            try:
                results[provider.name] = await provider.health_check()
            except Exception:
                results[provider.name] = False
        return results

    async def get_usage(self) -> Dict:
        """Get usage from all providers"""
        usage = {}
        for provider in self.providers:
            try:
                usage[provider.name] = await provider.usage()
            except Exception:
                usage[provider.name] = {"error": "unavailable"}
        return usage
