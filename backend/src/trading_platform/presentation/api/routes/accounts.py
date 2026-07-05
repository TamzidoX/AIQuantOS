"""Account management endpoints for authenticated platform users."""

from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm.attributes import flag_modified

from trading_platform.infrastructure.mt5 import (
    MT5ConnectionError,
    MT5ConnectionManager,
    MT5SessionInfo,
    MT5TerminalStatus,
    create_mt5_manager,
)
from trading_platform.models.core import Account, User
from trading_platform.monitoring.service import log_audit, record_metric
from trading_platform.presentation.dependencies import get_current_user, get_di_container
from trading_platform.presentation.schemas.core import UserSchema
from trading_platform.security import decrypt_secret, encrypt_secret

router = APIRouter(prefix="/accounts", tags=["accounts"])


class AccountCreateRequest(BaseModel):
    broker: str = Field(min_length=1)
    account_id: str = Field(min_length=1)
    currency: str | None = None
    mode: str = Field(default="paper")
    live_enabled: bool = False
    account_metadata: dict[str, Any] = Field(default_factory=dict)


class AccountConnectRequest(BaseModel):
    connection_name: str | None = None
    broker: str = Field(min_length=1)
    server: str = Field(min_length=1)
    login: str = Field(min_length=1)
    password: str = Field(min_length=1)
    account_id: str = Field(min_length=1)
    currency: str | None = None
    mode: str = Field(default="paper")
    live_enabled: bool = False
    account_metadata: dict[str, Any] = Field(default_factory=dict)


class AccountActionRequest(BaseModel):
    account_id: UUID


class AccountResponse(BaseModel):
    id: UUID
    owner_id: UUID
    connection_name: str | None = None
    broker: str
    account_id: str
    currency: str | None = None
    mode: str
    live_enabled: bool
    connected: bool = False
    status: str = "disconnected"
    last_sync: str | None = None
    account_metadata: dict[str, Any] = Field(default_factory=dict)


class AccountErrorResponse(BaseModel):
    success: bool = False
    error: str
    message: str


class ProfileUpdateRequest(BaseModel):
    display_name: str | None = None
    phone_number: str | None = None
    profile_picture_url: str | None = None
    password: str | None = None


def _sanitize_metadata(metadata: dict[str, Any]) -> dict[str, Any]:
    sanitized = metadata.copy()
    sanitized.pop("mt5_password", None)
    sanitized.pop("mt5_password_encrypted", None)
    sanitized.pop("mt5_password_secret", None)
    return sanitized


def _raise_error(status_code: int, error_code: str, message: str) -> HTTPException:
    return HTTPException(
        status_code=status_code,
        detail={"success": False, "error": error_code, "message": message},
    )


def _build_account_response(account: Account, connected: bool = False, status: str = "disconnected") -> dict[str, Any]:
    metadata = _sanitize_metadata(account.account_metadata or {})
    return {
        "id": account.id,
        "owner_id": account.user_id,
        "connection_name": metadata.get("connection_name"),
        "broker": account.broker,
        "account_id": account.account_id,
        "currency": account.currency,
        "mode": account.mode,
        "live_enabled": account.live_enabled,
        "connected": connected,
        "status": status,
        "last_sync": account.last_sync.isoformat() if account.last_sync else None,
        "account_metadata": metadata,
    }


def _metadata_from_session(metadata: dict[str, Any], session: MT5SessionInfo) -> dict[str, Any]:
    metadata["broker_server"] = session.broker_server
    metadata["broker_login"] = session.account_number
    metadata["mt5_status"] = session.connection_status.value
    metadata["trade_allowed"] = session.trade_allowed
    metadata["terminal_info"] = session.terminal_info
    metadata["mt5_version"] = session.version
    metadata["last_login_time"] = session.login_time
    return metadata


def _resolve_mt5_manager(container) -> MT5ConnectionManager:
    if container.has("mt5_manager"):
        return container.resolve("mt5_manager")
    manager = create_mt5_manager(container.resolve("settings"))
    container.register("mt5_manager", manager)
    return manager


@router.get("/me", response_model=UserSchema)
async def get_my_profile(current_user: User = Depends(get_current_user)) -> dict[str, Any]:
    """Return the currently authenticated user profile."""
    return {
        "id": current_user.id,
        "email": current_user.email,
        "display_name": current_user.display_name,
        "is_active": current_user.is_active,
    }


@router.put("/me", response_model=UserSchema)
async def update_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    container=Depends(get_di_container),
) -> dict[str, Any]:
    """Update the current user's editable profile fields."""
    session_factory = container.resolve("sessionmaker")
    repository_factory = container.resolve("user_repo_factory")

    async with session_factory() as session:
        repository = (
            repository_factory(session)
            if callable(repository_factory)
            else repository_factory
        )
        user = await repository.get_by_id(current_user.id)
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        if payload.display_name is not None:
            user.display_name = payload.display_name or None
        if payload.phone_number is not None:
            user.phone_number = payload.phone_number or None
        if payload.profile_picture_url is not None:
            user.profile_picture_url = payload.profile_picture_url or None
        if payload.password:
            from trading_platform.security import hash_password

            user.password_hash = hash_password(payload.password)
        await session.commit()

    return {
        "id": user.id,
        "email": user.email,
        "display_name": user.display_name,
        "phone_number": user.phone_number,
        "profile_picture_url": user.profile_picture_url,
        "provider": user.provider,
        "provider_id": user.provider_id,
        "is_active": user.is_active,
    }


@router.post("", response_model=AccountResponse, status_code=status.HTTP_201_CREATED)
async def create_account(
    payload: AccountCreateRequest,
    current_user: User = Depends(get_current_user),
    container=Depends(get_di_container),
) -> dict[str, Any]:
    """Create a new trading account for the authenticated user."""
    session_factory = container.resolve("sessionmaker")
    repository_factory = container.resolve("account_repo_factory")

    async with session_factory() as session:
        repository = (
            repository_factory(session)
            if callable(repository_factory)
            else repository_factory
        )
        account = Account(
            id=uuid4(),
            user_id=current_user.id,
            broker=payload.broker,
            account_id=payload.account_id,
            currency=payload.currency,
            live_enabled=payload.live_enabled,
            mode=payload.mode,
            account_metadata=_sanitize_metadata(payload.account_metadata.copy()),
        )
        await repository.save(account)
        await session.commit()

    record_metric(container, "accounts_created", 1.0)
    await log_audit(
        container,
        actor_id=current_user.id,
        action="create_account",
        resource="account",
        resource_id=account.id,
        after={
            "broker": account.broker,
            "account_id": account.account_id,
            "currency": account.currency,
            "mode": account.mode,
            "live_enabled": account.live_enabled,
            "account_metadata": account.account_metadata,
        },
    )

    return _build_account_response(account)


@router.post("/connect", response_model=AccountResponse, status_code=status.HTTP_201_CREATED)
async def connect_account(
    payload: AccountConnectRequest,
    current_user: User = Depends(get_current_user),
    container=Depends(get_di_container),
) -> dict[str, Any]:
    """Connect a trading account and establish a server-side MT5 session."""
    settings = container.resolve("settings")
    if payload.broker.strip().lower() not in {"mt5", "metatrader 5", "metatrader5"}:
        raise _raise_error(
            status.HTTP_400_BAD_REQUEST,
            "INVALID_BROKER",
            "Only MT5 broker accounts are supported for server-side connect.",
        )
    if payload.live_enabled:
        if not settings.is_live_trading:
            raise _raise_error(
                status.HTTP_403_FORBIDDEN,
                "LIVE_TRADING_DISABLED",
                "Live trading must be enabled in platform settings before connecting a live MT5 account.",
            )
        if not (
            settings.mt5_gateway_url.strip()
            or settings.mt5_enabled
            or settings.mt5_terminal_path.strip()
            or settings.mt5_wine_binary.strip()
        ):
            raise _raise_error(
                status.HTTP_403_FORBIDDEN,
                "LIVE_MT5_NOT_CONFIGURED",
                (
                    "Live MT5 login is not available because the server is not configured for MT5 gateway or terminal runtime. "
                    "Set MT5_GATEWAY_URL and MT5_GATEWAY_API_KEY, or configure a server-side MT5 terminal runtime."
                ),
            )

    if not payload.server or not payload.server.strip():
        raise _raise_error(
            status.HTTP_400_BAD_REQUEST,
            "INVALID_SERVER",
            "MT5 server is required.",
        )

    if not payload.login or not payload.login.strip() or not payload.login.strip().isdigit():
        raise _raise_error(
            status.HTTP_400_BAD_REQUEST,
            "INVALID_LOGIN",
            "MT5 login must be a numeric account number.",
        )

    if not payload.password or len(payload.password.strip()) < 6:
        raise _raise_error(
            status.HTTP_400_BAD_REQUEST,
            "INVALID_PASSWORD",
            "MT5 password is required and must be at least 6 characters.",
        )

    if payload.mode not in {"paper", "live"}:
        raise _raise_error(
            status.HTTP_400_BAD_REQUEST,
            "INVALID_ENVIRONMENT",
            "Trading environment must be either 'paper' or 'live'.",
        )

    mt5_manager = _resolve_mt5_manager(container)
    account_metadata = payload.account_metadata.copy()
    if payload.connection_name:
        account_metadata["connection_name"] = payload.connection_name
    account_metadata["broker_server"] = payload.server
    account_metadata["broker_login"] = payload.login
    account_metadata["mt5_status"] = "connecting"

    internal_account_id = str(uuid4())
    try:
        session_info = await mt5_manager.connect_account(
            account_id=internal_account_id,
            server=payload.server,
            login=payload.login,
            password=payload.password,
        )
    except MT5ConnectionError as exc:
        raise _raise_error(
            status.HTTP_400_BAD_REQUEST,
            exc.code.value if exc.code else "CONNECTION_FAILED",
            str(exc),
        ) from exc

    if session_info.account_number != payload.login:
        await mt5_manager.disconnect_account(internal_account_id)
        raise _raise_error(
            status.HTTP_400_BAD_REQUEST,
            "WRONG_ACCOUNT",
            "Authenticated MT5 account does not match the submitted login.",
        )

    settings = container.resolve("settings")
    account_metadata = _metadata_from_session(account_metadata, session_info)
    account_metadata["mt5_password_secret"] = encrypt_secret(payload.password, settings)

    session_factory = container.resolve("sessionmaker")
    repository_factory = container.resolve("account_repo_factory")

    async with session_factory() as session:
        repository = (
            repository_factory(session)
            if callable(repository_factory)
            else repository_factory
        )
        account = Account(
            id=UUID(internal_account_id),
            user_id=current_user.id,
            broker="MetaTrader 5",
            account_id=session_info.account_number,
            currency=payload.currency,
            live_enabled=payload.live_enabled,
            mode=payload.mode,
            account_metadata=account_metadata,
        )
        await repository.save(account)
        await session.commit()

    record_metric(container, "accounts_connected", 1.0)
    await log_audit(
        container,
        actor_id=current_user.id,
        action="connect_account",
        resource="account",
        resource_id=account.id,
        after={
            "broker": account.broker,
            "account_id": account.account_id,
            "broker_server": payload.server,
            "mode": account.mode,
            "live_enabled": account.live_enabled,
        },
    )

    return _build_account_response(account, connected=True, status="connected")


@router.post("/disconnect")
async def disconnect_account(
    payload: AccountActionRequest,
    current_user: User = Depends(get_current_user),
    container=Depends(get_di_container),
) -> dict[str, Any]:
    """Disconnect a server-side MT5 account session."""
    session_factory = container.resolve("sessionmaker")
    repository_factory = container.resolve("account_repo_factory")
    mt5_manager = _resolve_mt5_manager(container)

    async with session_factory() as session:
        repository = (
            repository_factory(session)
            if callable(repository_factory)
            else repository_factory
        )
        account = await repository.get_by_id(payload.account_id)
        if account is None or account.user_id != current_user.id:
            raise _raise_error(
                status.HTTP_404_NOT_FOUND,
                "ACCOUNT_NOT_FOUND",
                "Account not found.",
            )

        await mt5_manager.disconnect_account(str(account.id))
        account.account_metadata["mt5_status"] = "disconnected"
        flag_modified(account, "account_metadata")
        await session.commit()

    return {"account_id": payload.account_id, "status": "disconnected"}


@router.post("/reconnect")
async def reconnect_account(
    payload: AccountActionRequest,
    current_user: User = Depends(get_current_user),
    container=Depends(get_di_container),
) -> dict[str, Any]:
    """Reconnect a server-side MT5 account session."""
    session_factory = container.resolve("sessionmaker")
    repository_factory = container.resolve("account_repo_factory")
    mt5_manager = _resolve_mt5_manager(container)
    settings = container.resolve("settings")

    async with session_factory() as session:
        repository = (
            repository_factory(session)
            if callable(repository_factory)
            else repository_factory
        )
        account = await repository.get_by_id(payload.account_id)
        if account is None or account.user_id != current_user.id:
            raise _raise_error(
                status.HTTP_404_NOT_FOUND,
                "ACCOUNT_NOT_FOUND",
                "Account not found.",
            )
        try:
            if mt5_manager.get_session(str(account.id)) is None:
                password_secret = account.account_metadata.get("mt5_password_secret")
                broker_server = account.account_metadata.get("broker_server")
                broker_login = account.account_metadata.get("broker_login") or account.account_id
                if not password_secret or not broker_server:
                    raise MT5ConnectionError(
                        "Reconnect requires stored encrypted MT5 credentials. Re-enter the password in the Trading Accounts Panel.",
                    )
                password = decrypt_secret(str(password_secret), settings)
                await mt5_manager.connect_account(
                    account_id=str(account.id),
                    server=str(broker_server),
                    login=str(broker_login),
                    password=password,
                )
            else:
                await mt5_manager.reconnect_account(str(account.id))
            account.account_metadata["mt5_status"] = "connected"
            flag_modified(account, "account_metadata")
            await session.commit()
        except MT5ConnectionError as exc:
            raise _raise_error(
                status.HTTP_400_BAD_REQUEST,
                exc.code.value if exc.code else "RECONNECT_FAILED",
                str(exc),
            ) from exc

    return {"account_id": payload.account_id, "status": "reconnected"}


@router.get("", response_model=list[AccountResponse])
@router.get("/list", response_model=list[AccountResponse])
async def list_accounts(
    current_user: User = Depends(get_current_user),
    container=Depends(get_di_container),
) -> list[dict[str, Any]]:
    """List trading accounts owned by the authenticated user."""
    session_factory = container.resolve("sessionmaker")
    repository_factory = container.resolve("account_repo_factory")
    mt5_manager = _resolve_mt5_manager(container)

    async with session_factory() as session:
        repository = (
            repository_factory(session)
            if callable(repository_factory)
            else repository_factory
        )
        accounts = await repository.get_by_user(current_user.id)

    responses: list[dict[str, Any]] = []
    for account in accounts:
        session_info = mt5_manager.get_session(str(account.id))
        connected = session_info is not None and session_info.connection_status == MT5TerminalStatus.CONNECTED
        status = account.account_metadata.get("mt5_status", "connected" if connected else "disconnected")
        responses.append(_build_account_response(account, connected=connected, status=status))

    return responses


@router.delete("/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_account(
    account_id: UUID,
    current_user: User = Depends(get_current_user),
    container=Depends(get_di_container),
) -> None:
    """Delete a trading account and disconnect any MT5 session."""
    session_factory = container.resolve("sessionmaker")
    repository_factory = container.resolve("account_repo_factory")
    mt5_manager = _resolve_mt5_manager(container)

    async with session_factory() as session:
        repository = (
            repository_factory(session)
            if callable(repository_factory)
            else repository_factory
        )
        account = await repository.get_by_id(account_id)
        if account is None or account.user_id != current_user.id:
            raise _raise_error(
                status.HTTP_404_NOT_FOUND,
                "ACCOUNT_NOT_FOUND",
                "Account not found.",
            )

        await mt5_manager.disconnect_account(str(account.id))
        await repository.delete(account_id)
        await session.commit()


@router.get("/status")
async def account_status(
    current_user: User = Depends(get_current_user),
    container=Depends(get_di_container),
) -> dict[str, Any]:
    """Return current account connection statuses for the authenticated user."""
    session_factory = container.resolve("sessionmaker")
    repository_factory = container.resolve("account_repo_factory")
    mt5_manager = _resolve_mt5_manager(container)

    async with session_factory() as session:
        repository = (
            repository_factory(session)
            if callable(repository_factory)
            else repository_factory
        )
        accounts = await repository.get_by_user(current_user.id)

    statuses = []
    for account in accounts:
        session_info = mt5_manager.get_session(str(account.id))
        statuses.append(
            {
                "account_id": str(account.id),
                "broker_account_id": account.account_id,
                "broker": account.broker,
                "connected": session_info is not None,
                "status": account.account_metadata.get("mt5_status", "connected" if session_info else "disconnected"),
                "broker_server": account.account_metadata.get("broker_server"),
                "last_sync": account.last_sync.isoformat() if account.last_sync else None,
            }
        )

    return {"accounts": statuses}


@router.get("/health")
async def account_health(
    container=Depends(get_di_container),
) -> dict[str, Any]:
    """Return current health and MT5 service status."""
    mt5_manager = _resolve_mt5_manager(container)
    return mt5_manager.get_health()


@router.get("/{account_id}", response_model=AccountResponse)
async def get_account(
    account_id: UUID,
    current_user: User = Depends(get_current_user),
    container=Depends(get_di_container),
) -> dict[str, Any]:
    """Return a single trading account owned by the authenticated user."""
    session_factory = container.resolve("sessionmaker")
    repository_factory = container.resolve("account_repo_factory")
    mt5_manager = _resolve_mt5_manager(container)

    async with session_factory() as session:
        repository = (
            repository_factory(session)
            if callable(repository_factory)
            else repository_factory
        )
        account = await repository.get_by_id(account_id)

    if account is None or account.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Account not found",
        )

    session_info = mt5_manager.get_session(str(account.id))
    connected = session_info is not None and session_info.connection_status == MT5TerminalStatus.CONNECTED
    status = account.account_metadata.get("mt5_status", "connected" if connected else "disconnected")

    return _build_account_response(account, connected=connected, status=status)
