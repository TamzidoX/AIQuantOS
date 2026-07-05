"""Google Gemini AI integration."""

from abc import ABC, abstractmethod

import httpx

from trading_platform.core.config import Settings
from trading_platform.core.logging import get_logger

logger = get_logger("gemini")

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"


class GeminiClient(ABC):
    """Port for Gemini AI completions."""

    @abstractmethod
    async def generate(self, prompt: str) -> str:
        """Generate text from prompt."""


class HttpGeminiClient(GeminiClient):
    """HTTP client for Google Gemini REST API."""

    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None) -> None:
        self._settings = settings
        self._client = client or httpx.AsyncClient(timeout=30.0)

    async def generate(self, prompt: str) -> str:
        if not self._settings.gemini_api_key:
            logger.warning("Gemini API key not configured")
            return "Gemini API key not configured. Set GEMINI_API_KEY to enable AI features."

        url = (
            f"{GEMINI_API_BASE}/models/{self._settings.gemini_model}:generateContent"
            f"?key={self._settings.gemini_api_key}"
        )
        payload = {"contents": [{"parts": [{"text": prompt}]}]}
        response = await self._client.post(url, json=payload)
        response.raise_for_status()
        data = response.json()
        candidates = data.get("candidates", [])
        if not candidates:
            return ""
        parts = candidates[0].get("content", {}).get("parts", [])
        return parts[0].get("text", "") if parts else ""


def create_gemini_client(settings: Settings) -> GeminiClient:
    """Factory for Gemini client."""
    return HttpGeminiClient(settings)
