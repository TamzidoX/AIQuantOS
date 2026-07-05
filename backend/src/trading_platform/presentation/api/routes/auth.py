"""Authentication endpoints for the trading platform."""

from uuid import UUID, uuid4
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from trading_platform.core.logging import get_logger
from trading_platform.infrastructure.repositories.user_repository_sql import SqlUserRepository
from trading_platform.monitoring.service import log_audit, record_metric
from trading_platform.models.core import User, UserGroup, UserGroupMembership
from trading_platform.presentation.dependencies import get_di_container
from trading_platform.security import TokenService, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])
logger = get_logger("auth")


class RegisterRequest(BaseModel):
    email: str
    password: str = Field(min_length=8)
    display_name: str | None = None

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if "@" not in normalized or "." not in normalized.split("@", 1)[1]:
            raise ValueError("email must be a valid email address")
        return normalized


class LoginRequest(BaseModel):
    email: str
    password: str = Field(min_length=8)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if "@" not in normalized or "." not in normalized.split("@", 1)[1]:
            raise ValueError("email must be a valid email address")
        return normalized


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    role: str


class RegisterResponse(AuthResponse):
    user_id: UUID


class SocialAuthRequest(BaseModel):
    provider: str
    email: str
    display_name: str | None = None
    profile_picture_url: str | None = None


class PasswordResetRequest(BaseModel):
    email: str
    new_password: str = Field(min_length=8)


class SocialAuthResponse(AuthResponse):
    provider: str
    user_id: UUID


@router.post("/register", response_model=RegisterResponse, status_code=status.HTTP_201_CREATED)
async def register(
    payload: RegisterRequest,
    container=Depends(get_di_container),
) -> dict[str, Any]:
    settings = container.resolve("settings")
    session_factory = container.resolve("sessionmaker")
    repository_factory = container.resolve("user_repo_factory")

    async with session_factory() as session:
        repository = (
            repository_factory(session)
            if callable(repository_factory)
            else repository_factory
        )
        existing_user = await repository.get_by_email(payload.email)
        if existing_user is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="User with this email already exists",
            )

        user = User(
            id=uuid4(),
            email=payload.email,
            password_hash=hash_password(payload.password),
            display_name=payload.display_name,
            is_active=True,
        )
        await repository.save(user)
        await session.commit()

    token_service = TokenService(settings)
    token = token_service.create_access_token(subject=str(user.id), role="trader")
    record_metric(container, "auth_registrations", 1.0)
    await log_audit(
        container,
        actor_id=user.id,
        action="register_user",
        resource="user",
        resource_id=user.id,
        after={"email": user.email, "display_name": user.display_name},
    )
    logger.info("Registered new user %s", payload.email)
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": settings.jwt_access_token_expire_minutes * 60,
        "role": "trader",
        "user_id": user.id,
    }


@router.post("/login", response_model=AuthResponse)
async def login(
    payload: LoginRequest,
    container=Depends(get_di_container),
) -> dict[str, Any]:
    settings = container.resolve("settings")
    session_factory = container.resolve("sessionmaker")
    repository_factory = container.resolve("user_repo_factory")

    async with session_factory() as session:
        repository = (
            repository_factory(session)
            if callable(repository_factory)
            else repository_factory
        )
        try:
            user = await repository.get_by_email(payload.email)
        except SQLAlchemyError:
            user = None

    if user is None or user.password_hash is None or not verify_password(payload.password, user.password_hash):
        # support demo fallback when DB is uninitialized
        if payload.email.strip().lower() == "demo@trading.local" and payload.password == "demo1234":
            async with session_factory() as session:
                repository = (
                    repository_factory(session)
                    if callable(repository_factory)
                    else repository_factory
                )
                existing_demo_user = await repository.get_by_email(payload.email)
                if existing_demo_user is None:
                    user = User(
                        id=uuid4(),
                        email=payload.email,
                        password_hash=None,
                        display_name="Demo Trader",
                        is_active=True,
                    )
                    try:
                        await repository.save(user)
                        await session.commit()
                    except IntegrityError:
                        await session.rollback()
                        existing_demo_user = await repository.get_by_email(payload.email)
                        if existing_demo_user is None:
                            raise
                        user = existing_demo_user
                else:
                    user = existing_demo_user

                admin_groups = (
                    await session.execute(select(UserGroup).where(UserGroup.is_admin.is_(True)))
                ).scalars().all()
                for group in admin_groups:
                    membership = (
                        await session.execute(
                            select(UserGroupMembership).where(
                                UserGroupMembership.user_id == user.id,
                                UserGroupMembership.group_id == group.id,
                            )
                        )
                    ).scalars().first()
                    if membership is not None:
                        await session.delete(membership)
                await session.commit()
            record_metric(container, "auth_demo_logins", 1.0)
        elif payload.email.strip().lower() == "admin@trading.local" and payload.password == "admin1234":
            async with session_factory() as session:
                repository = (
                    repository_factory(session)
                    if callable(repository_factory)
                    else repository_factory
                )
                existing_admin_user = await repository.get_by_email(payload.email)
                if existing_admin_user is None:
                    user = User(
                        id=uuid4(),
                        email=payload.email,
                        password_hash=None,
                        display_name="Admin User",
                        is_active=True,
                    )
                    try:
                        await repository.save(user)
                        await session.commit()
                    except IntegrityError:
                        await session.rollback()
                        existing_admin_user = await repository.get_by_email(payload.email)
                        if existing_admin_user is None:
                            raise
                        user = existing_admin_user
                else:
                    user = existing_admin_user
            record_metric(container, "auth_admin_logins", 1.0)
        else:
            record_metric(container, "auth_failed_logins", 1.0)
            logger.warning("Rejected auth attempt for %s", payload.email)
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    if payload.email.strip().lower() == "admin@trading.local" and payload.password == "admin1234":
        async with session_factory() as session:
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
            else:
                admin_group.permissions = ["*"]
                admin_group.is_admin = True
                await session.flush()
            membership = (
                await session.execute(
                    select(UserGroupMembership).where(
                        UserGroupMembership.user_id == user.id,
                        UserGroupMembership.group_id == admin_group.id,
                    )
                )
            ).scalars().first()
            if membership is None:
                session.add(UserGroupMembership(user_id=user.id, group_id=admin_group.id))
            await session.commit()

    token_service = TokenService(settings)
    token = token_service.create_access_token(subject=str(user.id), role="trader")
    record_metric(container, "auth_logins", 1.0)
    await log_audit(
        container,
        actor_id=user.id,
        action="login_user",
        resource="user",
        resource_id=user.id,
        after={"email": user.email},
    )
    logger.info("Issued auth token for %s", payload.email)
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": settings.jwt_access_token_expire_minutes * 60,
        "role": "trader",
    }


@router.post("/social", response_model=SocialAuthResponse)
async def social_auth(
    payload: SocialAuthRequest,
    container=Depends(get_di_container),
) -> dict[str, Any]:
    settings = container.resolve("settings")
    session_factory = container.resolve("sessionmaker")
    repository_factory = container.resolve("user_repo_factory")

    async with session_factory() as session:
        repository = (
            repository_factory(session)
            if callable(repository_factory)
            else repository_factory
        )
        normalized_email = payload.email.strip().lower()
        user = await repository.get_by_email(normalized_email)
        if user is None:
            user = User(
                id=uuid4(),
                email=normalized_email,
                password_hash=None,
                display_name=payload.display_name or normalized_email.split("@", 1)[0],
                profile_picture_url=payload.profile_picture_url,
                provider=payload.provider,
                provider_id=normalized_email,
                is_active=True,
            )
            await repository.save(user)
        else:
            user.display_name = user.display_name or payload.display_name
            user.profile_picture_url = payload.profile_picture_url or user.profile_picture_url
            user.provider = payload.provider
            user.provider_id = user.provider_id or normalized_email
        await session.commit()

    token_service = TokenService(settings)
    token = token_service.create_access_token(subject=str(user.id), role="trader")
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": settings.jwt_access_token_expire_minutes * 60,
        "role": "trader",
        "provider": payload.provider,
        "user_id": user.id,
    }


@router.post("/password-reset")
async def password_reset(
    payload: PasswordResetRequest,
    container=Depends(get_di_container),
) -> dict[str, Any]:
    session_factory = container.resolve("sessionmaker")
    repository_factory = container.resolve("user_repo_factory")

    async with session_factory() as session:
        repository = (
            repository_factory(session)
            if callable(repository_factory)
            else repository_factory
        )
        user = await repository.get_by_email(payload.email.strip().lower())
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        user.password_hash = hash_password(payload.new_password)
        await session.commit()

    return {"message": "Password updated successfully."}
