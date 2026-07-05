"""System information endpoints."""

from typing import Any

from fastapi import APIRouter, Depends

from trading_platform import __version__
from trading_platform.core.container import Container, get_container_dependency
from trading_platform.domain.repositories import PlatformSettingsRepository

router = APIRouter()


@router.get("/system/info")
async def system_info(
    container: Container = Depends(get_container_dependency),
) -> dict[str, Any]:
    """Return system configuration summary (non-sensitive)."""
    settings = container.settings
    session_factory = container.resolve("sessionmaker")
    repository_factory = container.resolve("platform_settings_repository")

    site_title = settings.app_name
    footer_text = "A Project by Tamzid Hossain Patowary"
    footer_link_url = ""
    login_panel_title = "Secure trading workspace"
    login_panel_subtitle = "Manage your desk from one secure place."
    login_panel_badge = "Live platform"

    async with session_factory() as session:
        repository = (
            repository_factory(session) if callable(repository_factory) else repository_factory
        )
        stored_site_title = await repository.get("site_title")
        stored_footer_text = await repository.get("footer_text")
        stored_footer_link_url = await repository.get("footer_link_url")
        stored_login_panel_title = await repository.get("login_panel_title")
        stored_login_panel_subtitle = await repository.get("login_panel_subtitle")
        stored_login_panel_badge = await repository.get("login_panel_badge")

        if stored_site_title:
            site_title = str(stored_site_title)
        if stored_footer_text:
            footer_text = str(stored_footer_text)
        if stored_footer_link_url:
            footer_link_url = str(stored_footer_link_url)
        if stored_login_panel_title:
            login_panel_title = str(stored_login_panel_title)
        if stored_login_panel_subtitle:
            login_panel_subtitle = str(stored_login_panel_subtitle)
        if stored_login_panel_badge:
            login_panel_badge = str(stored_login_panel_badge)

    return {
        "app_name": site_title,
        "version": __version__,
        "environment": settings.app_env,
        "trading_mode": settings.effective_trading_mode.value,
        "live_trading_enabled": settings.live_trading_enabled,
        "live_trading_available": settings.can_use_live_trading,
        "mt5_enabled": settings.mt5_enabled,
        "developer": "Tamzid Hossain Patowary",
        "copyright": footer_text,
        "footer_link_url": footer_link_url,
        "login_panel_title": login_panel_title,
        "login_panel_subtitle": login_panel_subtitle,
        "login_panel_badge": login_panel_badge,
    }
