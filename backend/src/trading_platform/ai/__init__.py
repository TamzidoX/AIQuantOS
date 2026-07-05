"""AI analysis and signal enrichment module."""

from trading_platform.infrastructure.gemini import GeminiClient


class AIAnalyzer:
    """Wraps Gemini for trade analysis and narrative generation."""

    def __init__(self, client: GeminiClient) -> None:
        self._client = client

    async def analyze_symbol(self, symbol: str, context: str = "") -> str:
        """Request AI analysis for a trading symbol."""
        prompt = f"Provide a brief market analysis for {symbol}. Context: {context or 'none'}"
        return await self._client.generate(prompt)
