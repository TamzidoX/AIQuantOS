"""Platform metadata and developer info routes."""

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from trading_platform.application.commands.content import UpdateDeveloperProfileCommand
from trading_platform.application.handlers.content import (
    GetDeveloperProfileHandler,
    UpdateDeveloperProfileHandler,
)
from trading_platform.application.queries.content import GetDeveloperProfileQuery
from trading_platform.core.container import Container, get_container_dependency
from trading_platform.presentation.dependencies import SettingsDep

router = APIRouter(prefix="/platform", tags=["platform"])


class DeveloperProfileUpdateRequest(BaseModel):
    """Request payload for updating the developer profile."""

    name: str = Field(min_length=1)
    role: str = Field(min_length=1)
    summary: str = Field(min_length=1)
    skills: list[str] = Field(default_factory=list)
    research_interests: list[str] = Field(default_factory=list)
    social_links: dict[str, str] = Field(default_factory=dict)
    email: str = ""
    website: str = ""
    github: str = ""
    linkedin: str = ""
    portfolio: list[dict[str, Any]] = Field(default_factory=list)


def get_developer_profile_handler(
    container: Container = Depends(get_container_dependency),
) -> GetDeveloperProfileHandler:
    """Resolve the developer profile query handler."""
    return GetDeveloperProfileHandler(container)


def get_update_developer_profile_handler(
    container: Container = Depends(get_container_dependency),
) -> UpdateDeveloperProfileHandler:
    """Resolve the developer profile update handler."""
    return UpdateDeveloperProfileHandler(container)


@router.get("/info")
async def platform_info(settings: SettingsDep) -> dict[str, object]:
    """Return platform metadata including developer footer text."""
    return {
        "name": settings.app_name,
        "developer_name": settings.developer_name,
        "footer_text": settings.developer_footer_text,
        "trading_mode": settings.effective_trading_mode.value,
        "live_trading_enabled": settings.live_trading_enabled,
        "live_trading_available": settings.can_use_live_trading,
    }


@router.get("/developer")
async def developer_profile(
    handler: GetDeveloperProfileHandler = Depends(get_developer_profile_handler),
) -> dict[str, Any]:
    """Return the editable developer profile payload."""
    return await handler.handle(GetDeveloperProfileQuery())


@router.put("/developer")
async def update_developer_profile(
    payload: DeveloperProfileUpdateRequest,
    handler: UpdateDeveloperProfileHandler = Depends(get_update_developer_profile_handler),
) -> dict[str, Any]:
    """Persist an updated developer profile payload."""
    command = UpdateDeveloperProfileCommand(
        name=payload.name,
        role=payload.role,
        summary=payload.summary,
        skills=payload.skills,
        research_interests=payload.research_interests,
        social_links=payload.social_links,
        email=payload.email,
        website=payload.website,
        github=payload.github,
        linkedin=payload.linkedin,
        portfolio=payload.portfolio,
    )
    return await handler.handle(command)
