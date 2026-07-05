"""FastAPI dependency injection helpers."""

from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, Request, Security
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from trading_platform.core.config import Settings
from trading_platform.core.container import Container, get_container
from trading_platform.security import TokenService
from trading_platform.models.core import User

http_bearer = HTTPBearer(auto_error=False)


def get_settings_dep(request: Request) -> Settings:
    """Resolve Settings from the current app-scoped container."""
    return get_container(request).settings


SettingsDep = Annotated[Settings, Depends(get_settings_dep)]


async def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Security(http_bearer)],
) -> User:
    """Resolve the authenticated user from a bearer token."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Missing or invalid authorization header")

    container = get_container(request)
    settings = container.settings
    token_service = TokenService(settings)

    try:
        payload = token_service.decode_access_token(credentials.credentials)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    try:
        user_id = UUID(payload.get("sub", ""))
    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid token subject")

    session_factory = container.resolve("sessionmaker")
    repository_factory = container.resolve("user_repo_factory")

    async with session_factory() as session:
        repository = (
            repository_factory(session)
            if callable(repository_factory)
            else repository_factory
        )
        user = await repository.get_by_id(user_id)

    if user is None:
        raise HTTPException(status_code=401, detail="User not found")

    return user


def get_settings_dep(request: Request) -> Settings:
    """Resolve Settings from the current app-scoped container."""
    return get_container(request).settings


SettingsDep = Annotated[Settings, Depends(get_settings_dep)]


def get_di_container(request: Request) -> Container:
    """Return the current application DI container."""
    return get_container(request)
