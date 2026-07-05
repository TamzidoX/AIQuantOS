"""Core SQLAlchemy ORM models used by the trading platform.

These models are intentionally concise; they are a starting point for
the domain layer and have been designed for use with async SQLAlchemy.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .base import Base


class User(Base):
    """Application user."""

    __tablename__ = "users"

    id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False)
    password_hash: Mapped[str | None] = mapped_column(Text, nullable=True)
    display_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    phone_number: Mapped[str | None] = mapped_column(String(32), nullable=True)
    profile_picture_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    provider: Mapped[str | None] = mapped_column(String(50), nullable=True)
    provider_id: Mapped[str | None] = mapped_column(String(200), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)


class Role(Base):
    __tablename__ = "roles"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)


class UserRole(Base):
    __tablename__ = "user_roles"
    user_id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), primary_key=True)
    role_id: Mapped[int] = mapped_column(Integer, ForeignKey("roles.id"), primary_key=True)


class UserGroup(Base):
    __tablename__ = "user_groups"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    permissions: Mapped[list[str]] = mapped_column(JSON, default=list)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)


class UserGroupMembership(Base):
    __tablename__ = "user_group_memberships"

    user_id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), primary_key=True)
    group_id: Mapped[int] = mapped_column(Integer, ForeignKey("user_groups.id"), primary_key=True)


class Account(Base):
    __tablename__ = "accounts"

    id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    user_id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    broker: Mapped[str] = mapped_column(String(200), nullable=False)
    account_id: Mapped[str] = mapped_column(String(200), nullable=False)
    currency: Mapped[str | None] = mapped_column(String(10), nullable=True)
    live_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    mode: Mapped[str] = mapped_column(String(20), default="paper")
    last_sync: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    account_metadata: Mapped[Any] = mapped_column(JSON, default={})

    owner = relationship("User", backref="accounts")

    __table_args__ = (
        Index("ix_accounts_user", "user_id"),
        Index("uq_accounts_broker_account", "broker", "account_id", unique=True),
    )


class Instrument(Base):
    __tablename__ = "instruments"
    id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(100), nullable=False)
    exchange: Mapped[str | None] = mapped_column(String(100), nullable=True)
    asset_class: Mapped[str | None] = mapped_column(String(50), nullable=True)
    tick_size: Mapped[Numeric | None] = mapped_column(Numeric, nullable=True)
    tick_value: Mapped[Numeric | None] = mapped_column(Numeric, nullable=True)
    contract_spec: Mapped[Any] = mapped_column(JSON, default={})

    __table_args__ = (Index("uq_instruments_symbol_exchange", "symbol", "exchange", unique=True),)


class Candle(Base):
    __tablename__ = "candles"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    instrument_id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("instruments.id"), nullable=False)
    time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    tf: Mapped[str] = mapped_column(String(10), nullable=False)
    open: Mapped[Numeric] = mapped_column(Numeric, nullable=False)
    high: Mapped[Numeric] = mapped_column(Numeric, nullable=False)
    low: Mapped[Numeric] = mapped_column(Numeric, nullable=False)
    close: Mapped[Numeric] = mapped_column(Numeric, nullable=False)
    volume: Mapped[Numeric | None] = mapped_column(Numeric, nullable=True)

    __table_args__ = (
        Index("ix_candles_instrument_tf_time", "instrument_id", "tf", "time"),
    )


class Tick(Base):
    __tablename__ = "ticks"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    instrument_id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("instruments.id"), nullable=False)
    time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    bid: Mapped[Numeric | None] = mapped_column(Numeric, nullable=True)
    ask: Mapped[Numeric | None] = mapped_column(Numeric, nullable=True)
    last: Mapped[Numeric | None] = mapped_column(Numeric, nullable=True)
    volume: Mapped[Numeric | None] = mapped_column(Numeric, nullable=True)

    __table_args__ = (Index("ix_ticks_instrument_time", "instrument_id", "time"),)


class Order(Base):
    __tablename__ = "orders"
    id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    account_id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=False)
    user_id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    instrument_id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("instruments.id"), nullable=False)
    side: Mapped[str] = mapped_column(String(10), nullable=False)
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    price: Mapped[Numeric | None] = mapped_column(Numeric, nullable=True)
    volume: Mapped[Numeric] = mapped_column(Numeric, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending")
    placed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    meta: Mapped[Any] = mapped_column(JSON, default={})

    __table_args__ = (
        Index("ix_orders_account_status", "account_id", "status"),
        Index("ix_orders_instrument_placed", "instrument_id", "placed_at"),
    )


class Trade(Base):
    __tablename__ = "trades"
    id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    order_id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("orders.id"), nullable=False)
    position_id: Mapped[str | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("positions.id"), nullable=True)
    exec_price: Mapped[Numeric] = mapped_column(Numeric, nullable=False)
    exec_volume: Mapped[Numeric] = mapped_column(Numeric, nullable=False)
    exec_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    commission: Mapped[Numeric | None] = mapped_column(Numeric, nullable=True)
    slippage: Mapped[Numeric | None] = mapped_column(Numeric, nullable=True)
    meta: Mapped[Any] = mapped_column(JSON, default={})

    __table_args__ = (Index("ix_trades_exec_time", "exec_time"),)


class Position(Base):
    __tablename__ = "positions"
    id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    account_id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("accounts.id"), nullable=False)
    instrument_id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("instruments.id"), nullable=False)
    open_volume: Mapped[Numeric] = mapped_column(Numeric, nullable=False)
    avg_price: Mapped[Numeric] = mapped_column(Numeric, nullable=False)
    unrealized_pnl: Mapped[Numeric | None] = mapped_column(Numeric, nullable=True)
    opened_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (Index("ix_positions_account_instrument", "account_id", "instrument_id"),)


class Strategy(Base):
    __tablename__ = "strategies"
    id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    owner_id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class StrategyVersion(Base):
    __tablename__ = "strategy_versions"
    id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    strategy_id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("strategies.id"), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    artifact_ref: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class StrategyConfig(Base):
    __tablename__ = "strategy_configs"
    id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    strategy_version_id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("strategy_versions.id"), nullable=False)
    config: Mapped[Any] = mapped_column(JSON, default={})


class BacktestRun(Base):
    __tablename__ = "backtest_runs"
    id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    strategy_version_id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("strategy_versions.id"), nullable=False)
    user_id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    params: Mapped[Any] = mapped_column(JSON, default={})
    start_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    end_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="pending")
    result_summary: Mapped[Any] = mapped_column(JSON, default={})


class JournalEntry(Base):
    __tablename__ = "journal_entries"
    id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    user_id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    entry_type: Mapped[str] = mapped_column(String(50), nullable=False)
    ref_id: Mapped[str | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    content: Mapped[Any] = mapped_column(JSON, default={})
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class Event(Base):
    __tablename__ = "events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    aggregate_id: Mapped[str | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    aggregate_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    payload: Mapped[Any] = mapped_column(JSON, default={})


class Secret(Base):
    __tablename__ = "secrets"
    id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    owner_type: Mapped[str] = mapped_column(String(100), nullable=False)
    owner_id: Mapped[str] = mapped_column(PG_UUID(as_uuid=True), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    value: Mapped[bytes] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)


class PlatformSetting(Base):
    __tablename__ = "platform_settings"
    key: Mapped[str] = mapped_column(String(200), primary_key=True)
    value: Mapped[Any] = mapped_column(JSON, default={})


class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor_id: Mapped[str | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    action: Mapped[str] = mapped_column(String(200), nullable=False)
    resource: Mapped[str | None] = mapped_column(String(200), nullable=True)
    resource_id: Mapped[str | None] = mapped_column(PG_UUID(as_uuid=True), nullable=True)
    before: Mapped[Any] = mapped_column(JSON, default={})
    after: Mapped[Any] = mapped_column(JSON, default={})
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
