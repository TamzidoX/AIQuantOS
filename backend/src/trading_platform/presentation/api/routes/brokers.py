"""Broker connection and sync endpoints for Phase 3."""

from datetime import datetime, UTC
from typing import Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from trading_platform.infrastructure.mt5 import MT5ConnectionError, MT5ConnectionManager
from trading_platform.models.core import Account, User
from trading_platform.monitoring.service import log_audit, record_metric
from trading_platform.presentation.dependencies import get_current_user, get_di_container

router = APIRouter(prefix="/brokers", tags=["brokers"])


class BrokerServerOption(BaseModel):
    label: str
    value: str
    country: str | None = None
    type: str | None = None


class BrokerServersResponse(BaseModel):
    broker: str
    servers: list[BrokerServerOption]


class BrokerConnectRequest(BaseModel):
    broker: str = Field(min_length=1)
    server: str | None = None
    login: str | None = None
    password: str | None = None
    account_id: str = Field(min_length=1)
    currency: str | None = None
    mode: str = Field(default="paper")
    live_enabled: bool = False
    account_metadata: dict[str, Any] = Field(default_factory=dict)


class BrokerConnectionResponse(BaseModel):
    id: UUID
    owner_id: UUID
    broker: str
    account_id: str
    currency: str | None
    mode: str
    live_enabled: bool
    last_sync: datetime | None = None
    account_metadata: dict[str, Any]
    connected: bool = False


@router.get("/servers", response_model=BrokerServersResponse)
async def list_broker_servers(broker: str | None = None) -> BrokerServersResponse:
    """Return a broker-specific server catalog for the UI connection flow."""
    broker_name = (broker or "MetaTrader 5").strip().lower()
    if broker_name in {"mt5", "metatrader 5", "metatrader5"}:
        servers = [
            BrokerServerOption(label="MetaQuotes-Demo", value="MetaQuotes-Demo", country="Global", type="demo"),
            BrokerServerOption(label="MetaQuotes-Real", value="MetaQuotes-Real", country="Global", type="real"),
            BrokerServerOption(label="MetaQuotes-ECN", value="MetaQuotes-ECN", country="Global", type="ecn"),
        ]
    elif broker_name in {"binance", "crypto"}:
        servers = [
            BrokerServerOption(label="Binance Spot", value="binance-spot", country="Global", type="spot"),
            BrokerServerOption(label="Binance Futures", value="binance-futures", country="Global", type="futures"),
        ]
    else:
        servers = [
            BrokerServerOption(label="Default", value="default", country="Global", type="default"),
        ]

    return BrokerServersResponse(broker=broker_name, servers=servers)


@router.post("/connect", response_model=BrokerConnectionResponse, status_code=status.HTTP_201_CREATED)
async def connect_broker(
    payload: BrokerConnectRequest,
    current_user: User = Depends(get_current_user),
    container=Depends(get_di_container),
) -> BrokerConnectionResponse:
    """Connect a broker account and persist the broker connection metadata."""
    settings = container.resolve("settings")
    if payload.live_enabled:
        if not settings.is_live_trading:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Live trading must be enabled in platform settings before connecting a live broker account",
            )
        if not (settings.mt5_gateway_url.strip() or settings.mt5_enabled or settings.mt5_terminal_path.strip() or settings.mt5_wine_binary.strip()):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    "Live MT5 login is not available because the server is not configured for MT5 gateway or terminal runtime. "
                    "Set MT5_GATEWAY_URL and MT5_GATEWAY_API_KEY, or configure a server-side MT5 terminal runtime."
                ),
            )

    mt5_manager: MT5ConnectionManager = container.resolve("mt5_manager")
    account_metadata = payload.account_metadata.copy()
    if payload.server:
        account_metadata["broker_server"] = payload.server
    if payload.login:
        account_metadata["broker_login"] = payload.login

    is_mt5 = payload.broker.strip().lower() in {"mt5", "metatrader 5", "metatrader5"}
    account_uuid = str(uuid4())
    if is_mt5:
        if not payload.server or not payload.login or not payload.password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="MT5 server, login, and password are required to create a broker connection.",
            )
        try:
            await mt5_manager.connect_account(
                account_id=account_uuid,
                server=payload.server,
                login=payload.login,
                password=payload.password,
            )
        except MT5ConnectionError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc

    session_factory = container.resolve("sessionmaker")
    repository_factory = container.resolve("account_repo_factory")

    async with session_factory() as session:
        repository = (
            repository_factory(session)
            if callable(repository_factory)
            else repository_factory
        )
        account = Account(
            id=account_uuid,
            user_id=current_user.id,
            broker=payload.broker,
            account_id=payload.account_id,
            currency=payload.currency,
            mode=payload.mode,
            live_enabled=payload.live_enabled,
            account_metadata=account_metadata,
        )
        await repository.save(account)
        await session.commit()

    record_metric(container, "broker_connections", 1.0)
    await log_audit(
        container,
        actor_id=current_user.id,
        action="connect_broker",
        resource="broker_connection",
        resource_id=account.id,
        after={
            "broker": account.broker,
            "account_id": account.account_id,
            "currency": account.currency,
            "live_enabled": account.live_enabled,
            "account_metadata": account.account_metadata,
        },
    )

    return BrokerConnectionResponse(
        id=account.id,
        owner_id=account.user_id,
        broker=account.broker,
        account_id=account.account_id,
        currency=account.currency,
        mode=account.mode,
        live_enabled=account.live_enabled,
        last_sync=account.last_sync,
        account_metadata=account.account_metadata,
        connected=is_mt5,
    )


@router.get("/{broker_id}/sync")
async def sync_broker(
    broker_id: UUID,
    current_user: User = Depends(get_current_user),
    container=Depends(get_di_container),
) -> dict[str, Any]:
    """Trigger a manual broker sync and update account sync metadata."""
    session_factory = container.resolve("sessionmaker")
    repository_factory = container.resolve("account_repo_factory")
    mt5_manager: MT5ConnectionManager = container.resolve("mt5_manager")

    async with session_factory() as session:
        repository = (
            repository_factory(session)
            if callable(repository_factory)
            else repository_factory
        )
        account = await repository.get_by_id(broker_id)
        if account is None or account.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Broker connection not found")

        if account.broker.strip().lower() in {"mt5", "metatrader 5", "metatrader5"}:
            if mt5_manager.get_session(str(account.id)) is None:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="MT5 account is not connected")
            tick = await mt5_manager.get_tick("EURUSD", account_id=str(account.id))
            account.account_metadata["last_sync_symbol"] = tick.symbol
            account.account_metadata["last_sync_tick"] = {"bid": tick.bid, "ask": tick.ask}
        else:
            tick = None

        account.last_sync = datetime.now(UTC)
        await session.commit()

    return {
        "broker_id": str(account.id),
        "status": "synced",
        "last_sync": account.last_sync.isoformat(),
        "broker": account.broker,
        "tick": {
            "symbol": tick.symbol,
            "bid": tick.bid,
            "ask": tick.ask,
        }
        if tick is not None
        else None,
    }


@router.get("/{broker_id}/symbols")
async def broker_symbols(
    broker_id: UUID,
    current_user: User = Depends(get_current_user),
    container=Depends(get_di_container),
) -> dict[str, Any]:
    """Return the synced symbol list for a connected broker account."""
    session_factory = container.resolve("sessionmaker")
    repository_factory = container.resolve("account_repo_factory")
    mt5_manager: MT5ConnectionManager = container.resolve("mt5_manager")

    async with session_factory() as session:
        repository = (
            repository_factory(session)
            if callable(repository_factory)
            else repository_factory
        )
        account = await repository.get_by_id(broker_id)
        if account is None or account.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Broker connection not found")

    session_info = mt5_manager.get_session(str(account.id))
    symbols = session_info.tradable_pairs if session_info is not None else []

    return {
        "broker_id": str(account.id),
        "broker": account.broker,
        "symbols": [{"symbol": symbol, "exchange": "MT5", "asset_class": "unknown"} for symbol in symbols],
    }
