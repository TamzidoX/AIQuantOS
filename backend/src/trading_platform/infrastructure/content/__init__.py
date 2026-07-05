"""Content services for editable platform content."""

from __future__ import annotations

from typing import Any

from trading_platform.core.logging import get_logger
from trading_platform.domain.entities import DeveloperProfile
from trading_platform.domain.repositories import DeveloperProfileRepository


class InMemoryDeveloperProfileRepository(DeveloperProfileRepository):
    """Simple in-memory repository for browser-editable developer content."""

    def __init__(self, default_profile: DeveloperProfile | None = None) -> None:
        self._profile = default_profile
        self._logger = get_logger("content")

    async def get_profile(self) -> DeveloperProfile:
        """Return the stored profile or a default profile instance."""
        if self._profile is None:
            self._profile = self._build_default_profile()
        return self._profile

    async def save_profile(self, profile: DeveloperProfile) -> DeveloperProfile:
        """Persist an updated profile payload."""
        self._profile = profile
        self._logger.info("Saved developer profile for %s", profile.name)
        return profile

    def _build_default_profile(self) -> DeveloperProfile:
        return DeveloperProfile(
            name="Tamzid Hossain Patowary",
            role="Principal Software Architect & Quantitative Trading Engineer",
            summary=(
                "Building autonomous, research-first trading systems with enterprise-grade "
                "architecture and browser-based tooling."
            ),
            skills=[
                "Python",
                "FastAPI",
                "React",
                "TypeScript",
                "System Design",
                "Quantitative Research",
            ],
            research_interests=["AI-assisted trading", "Risk management", "Market microstructure"],
            social_links={"github": "https://github.com", "linkedin": "https://linkedin.com"},
            email="contact@example.com",
            website="https://example.com",
            github="https://github.com",
            linkedin="https://linkedin.com",
            portfolio=[{"title": "AI Quant OS", "description": "Enterprise trading platform"}],
        )
