"""Handlers for editable platform content queries and commands."""

from __future__ import annotations

from typing import Any

from trading_platform.application.commands.content import UpdateDeveloperProfileCommand
from trading_platform.application.queries.content import GetDeveloperProfileQuery
from trading_platform.core.container import Container
from trading_platform.core.logging import get_logger
from trading_platform.domain.entities import DeveloperProfile
from trading_platform.domain.repositories import DeveloperProfileRepository


class GetDeveloperProfileHandler:
    """Handle developer profile read requests."""

    def __init__(self, container: Container) -> None:
        self._container = container
        self._logger = get_logger("content")

    async def handle(self, query: GetDeveloperProfileQuery) -> dict[str, Any]:
        """Return the developer profile payload."""
        repository: DeveloperProfileRepository = self._container.resolve("developer_profile_repository")
        profile = await repository.get_profile()
        self._logger.debug("Fetched developer profile for %s", profile.name)
        return self._serialize_profile(profile)

    def _serialize_profile(self, profile: DeveloperProfile) -> dict[str, Any]:
        return {
            "name": profile.name,
            "role": profile.role,
            "summary": profile.summary,
            "skills": profile.skills,
            "research_interests": profile.research_interests,
            "social_links": profile.social_links,
            "email": profile.email,
            "website": profile.website,
            "github": profile.github,
            "linkedin": profile.linkedin,
            "portfolio": profile.portfolio,
        }


class UpdateDeveloperProfileHandler:
    """Handle developer profile update requests."""

    def __init__(self, container: Container) -> None:
        self._container = container
        self._logger = get_logger("content")

    async def handle(self, command: UpdateDeveloperProfileCommand) -> dict[str, Any]:
        """Persist a developer profile update and return the updated payload."""
        repository: DeveloperProfileRepository = self._container.resolve("developer_profile_repository")
        profile = DeveloperProfile(
            name=command.name,
            role=command.role,
            summary=command.summary,
            skills=command.skills,
            research_interests=command.research_interests,
            social_links=command.social_links,
            email=command.email,
            website=command.website,
            github=command.github,
            linkedin=command.linkedin,
            portfolio=command.portfolio,
        )
        updated_profile = await repository.save_profile(profile)
        self._logger.info("Updated developer profile for %s", updated_profile.name)
        return {
            "name": updated_profile.name,
            "role": updated_profile.role,
            "summary": updated_profile.summary,
            "skills": updated_profile.skills,
            "research_interests": updated_profile.research_interests,
            "social_links": updated_profile.social_links,
            "email": updated_profile.email,
            "website": updated_profile.website,
            "github": updated_profile.github,
            "linkedin": updated_profile.linkedin,
            "portfolio": updated_profile.portfolio,
        }
