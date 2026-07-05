"""Administrative group management endpoints."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from trading_platform.core.logging import get_logger
from trading_platform.domain.repositories import PlatformSettingsRepository
from trading_platform.models.core import User, UserGroup, UserGroupMembership
from trading_platform.presentation.dependencies import get_current_user, get_di_container

router = APIRouter(prefix="/admin", tags=["admin"])
logger = get_logger("admin")


class GroupCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str | None = None
    permissions: list[str] = Field(default_factory=list)
    is_admin: bool = False


class GroupUpdateRequest(GroupCreateRequest):
    pass


class GroupResponse(BaseModel):
    id: int
    name: str
    description: str | None
    permissions: list[str]
    is_admin: bool
    member_count: int


class GroupListResponse(BaseModel):
    groups: list[GroupResponse]


class AssignUserRequest(BaseModel):
    email: str = Field(min_length=3)


class PromoteUserRequest(BaseModel):
    email: str = Field(min_length=3)


class AdminMeResponse(BaseModel):
    is_admin: bool
    email: str
    groups: list[GroupResponse]


class SiteSettingsResponse(BaseModel):
    site_title: str = ""
    site_logo_url: str = ""
    footer_text: str = ""
    footer_link_url: str | None = None
    login_panel_title: str | None = None
    login_panel_subtitle: str | None = None
    login_panel_badge: str | None = None

    model_config = {"extra": "ignore"}


async def ensure_admin_group_membership(session: AsyncSession, user_id: UUID, email: str, *, is_admin: bool = False) -> UserGroup:
    """Ensure the default admin group exists and a user may be attached to it."""
    admin_group = (await session.execute(select(UserGroup).where(UserGroup.name == "admin"))).scalars().first()
    if admin_group is None:
        admin_group = UserGroup(
            name="admin",
            description="Full platform administration",
            permissions=["*"],
            is_admin=True,
        )
        session.add(admin_group)
        await session.flush()

    should_grant_admin = is_admin
    if should_grant_admin:
        membership = (
            await session.execute(
                select(UserGroupMembership).where(
                    UserGroupMembership.user_id == user_id,
                    UserGroupMembership.group_id == admin_group.id,
                )
            )
        ).scalars().first()
        if membership is None:
            session.add(UserGroupMembership(user_id=user_id, group_id=admin_group.id))
            await session.flush()

    return admin_group


async def is_user_admin(session: AsyncSession, user_id: UUID) -> bool:
    admin_group = (await session.execute(select(UserGroup).where(UserGroup.is_admin.is_(True)))).scalars().first()
    if admin_group is None:
        return False
    membership = (
        await session.execute(
            select(UserGroupMembership).where(
                UserGroupMembership.user_id == user_id,
                UserGroupMembership.group_id == admin_group.id,
            )
        )
    ).scalars().first()
    return membership is not None


def _normalize_permissions(permissions: list[str] | None) -> list[str]:
    return [permission.strip() for permission in (permissions or []) if permission and permission.strip()]


async def _require_admin_access(session: AsyncSession, current_user: User) -> None:
    await ensure_admin_group_membership(session, current_user.id, current_user.email, is_admin=False)
    if await is_user_admin(session, current_user.id):
        return
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin privileges required")


async def _serialize_group(session: AsyncSession, group: UserGroup) -> GroupResponse:
    member_count = (
        await session.execute(
            select(UserGroupMembership).where(UserGroupMembership.group_id == group.id)
        )
    ).scalars().all()
    return GroupResponse(
        id=group.id,
        name=group.name,
        description=group.description,
        permissions=list(group.permissions or []),
        is_admin=group.is_admin,
        member_count=len(member_count),
    )


@router.get("/site-settings", response_model=SiteSettingsResponse)
async def get_site_settings(
    current_user: User = Depends(get_current_user),
    container=Depends(get_di_container),
) -> dict[str, Any]:
    session_factory = container.resolve("sessionmaker")
    repository_factory = container.resolve("platform_settings_repository")

    async with session_factory() as session:
        await _require_admin_access(session, current_user)
        repository = (
            repository_factory(session) if callable(repository_factory) else repository_factory
        )
        site_title = await repository.get("site_title") or "AI Trading Platform"
        site_logo_url = await repository.get("site_logo_url") or ""
        footer_text = await repository.get("footer_text") or "© A Project by Tamzid Hossain Patowary"
        footer_link_url = await repository.get("footer_link_url") or ""
        login_panel_title = await repository.get("login_panel_title") or "Secure trading workspace"
        login_panel_subtitle = await repository.get("login_panel_subtitle") or "Manage your desk from one secure place."
        login_panel_badge = await repository.get("login_panel_badge") or "Live platform"
        return {
            "site_title": str(site_title),
            "site_logo_url": str(site_logo_url),
            "footer_text": str(footer_text),
            "footer_link_url": str(footer_link_url),
            "login_panel_title": str(login_panel_title),
            "login_panel_subtitle": str(login_panel_subtitle),
            "login_panel_badge": str(login_panel_badge),
        }


@router.put("/site-settings", response_model=SiteSettingsResponse)
async def update_site_settings(
    payload: SiteSettingsResponse,
    current_user: User = Depends(get_current_user),
    container=Depends(get_di_container),
) -> dict[str, Any]:
    session_factory = container.resolve("sessionmaker")
    repository_factory = container.resolve("platform_settings_repository")

    async with session_factory() as session:
        await _require_admin_access(session, current_user)
        repository = (
            repository_factory(session) if callable(repository_factory) else repository_factory
        )
        await repository.save("site_title", payload.site_title)
        await repository.save("site_logo_url", payload.site_logo_url)
        await repository.save("footer_text", payload.footer_text)
        await repository.save("footer_link_url", payload.footer_link_url or "")
        await repository.save("login_panel_title", payload.login_panel_title or "")
        await repository.save("login_panel_subtitle", payload.login_panel_subtitle or "")
        await repository.save("login_panel_badge", payload.login_panel_badge or "")
        await session.commit()
        return payload.model_dump()


@router.get("/me", response_model=AdminMeResponse)
async def get_admin_me(
    current_user: User = Depends(get_current_user),
    container=Depends(get_di_container),
) -> dict[str, Any]:
    session_factory = container.resolve("sessionmaker")
    async with session_factory() as session:
        await ensure_admin_group_membership(session, current_user.id, current_user.email, is_admin=False)
        admin_groups = [
            await _serialize_group(session, group)
            for group in (
                await session.execute(
                    select(UserGroup)
                    .join(UserGroupMembership, UserGroupMembership.group_id == UserGroup.id)
                    .where(UserGroupMembership.user_id == current_user.id)
                    .order_by(UserGroup.id)
                )
            ).scalars().all()
        ]
        return {
            "is_admin": await is_user_admin(session, current_user.id),
            "email": current_user.email,
            "groups": admin_groups,
        }


@router.get("/groups", response_model=GroupListResponse)
async def list_groups(
    current_user: User = Depends(get_current_user),
    container=Depends(get_di_container),
) -> dict[str, Any]:
    session_factory = container.resolve("sessionmaker")
    async with session_factory() as session:
        await _require_admin_access(session, current_user)
        groups = (
            await session.execute(select(UserGroup).order_by(UserGroup.id))
        ).scalars().all()
        return {"groups": [await _serialize_group(session, group) for group in groups]}


@router.post("/groups", response_model=GroupResponse, status_code=status.HTTP_201_CREATED)
async def create_group(
    payload: GroupCreateRequest,
    current_user: User = Depends(get_current_user),
    container=Depends(get_di_container),
) -> dict[str, Any]:
    session_factory = container.resolve("sessionmaker")
    async with session_factory() as session:
        await _require_admin_access(session, current_user)
        existing_group = (
            await session.execute(select(UserGroup).where(UserGroup.name == payload.name.strip().lower()))
        ).scalars().first()
        if existing_group is not None:
            raise HTTPException(status_code=409, detail="Group name already exists")

        group = UserGroup(
            name=payload.name.strip().lower(),
            description=payload.description,
            permissions=_normalize_permissions(payload.permissions),
            is_admin=payload.is_admin,
        )
        session.add(group)
        await session.flush()
        await session.commit()
        return (await _serialize_group(session, group)).model_dump()


@router.put("/groups/{group_id}", response_model=GroupResponse)
async def update_group(
    group_id: int,
    payload: GroupUpdateRequest,
    current_user: User = Depends(get_current_user),
    container=Depends(get_di_container),
) -> dict[str, Any]:
    session_factory = container.resolve("sessionmaker")
    async with session_factory() as session:
        await _require_admin_access(session, current_user)
        group = await session.get(UserGroup, group_id)
        if group is None:
            raise HTTPException(status_code=404, detail="Group not found")

        group.name = payload.name.strip().lower()
        group.description = payload.description
        group.permissions = _normalize_permissions(payload.permissions)
        group.is_admin = payload.is_admin
        await session.commit()
        return (await _serialize_group(session, group)).model_dump()


@router.delete("/groups/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_group(
    group_id: int,
    current_user: User = Depends(get_current_user),
    container=Depends(get_di_container),
) -> None:
    session_factory = container.resolve("sessionmaker")
    async with session_factory() as session:
        await _require_admin_access(session, current_user)
        group = await session.get(UserGroup, group_id)
        if group is None:
            raise HTTPException(status_code=404, detail="Group not found")
        await session.delete(group)
        await session.commit()


@router.post("/groups/{group_id}/users", response_model=GroupResponse)
async def assign_user_to_group(
    group_id: int,
    payload: AssignUserRequest,
    current_user: User = Depends(get_current_user),
    container=Depends(get_di_container),
) -> dict[str, Any]:
    session_factory = container.resolve("sessionmaker")
    async with session_factory() as session:
        await _require_admin_access(session, current_user)
        group = await session.get(UserGroup, group_id)
        if group is None:
            raise HTTPException(status_code=404, detail="Group not found")

        repository = container.resolve("user_repo_factory")
        repository = repository(session) if callable(repository) else repository
        user = await repository.get_by_email(payload.email)
        if user is None:
            raise HTTPException(status_code=404, detail="User not found")

        membership = (
            await session.execute(
                select(UserGroupMembership).where(
                    UserGroupMembership.user_id == user.id,
                    UserGroupMembership.group_id == group.id,
                )
            )
        ).scalars().first()
        if membership is None:
            session.add(UserGroupMembership(user_id=user.id, group_id=group.id))
            await session.flush()
        await session.commit()
        return (await _serialize_group(session, group)).model_dump()
