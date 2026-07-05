"""Pydantic schemas for API presentation layer."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field, UUID4


class UserSchema(BaseModel):
    id: UUID4
    email: str
    display_name: Optional[str]
    phone_number: Optional[str] = None
    profile_picture_url: Optional[str] = None
    provider: Optional[str] = None
    provider_id: Optional[str] = None
    is_active: bool = True


class AccountSchema(BaseModel):
    id: UUID4
    broker: str
    account_id: str
    currency: Optional[str]
    mode: str = Field("paper")


class InstrumentSchema(BaseModel):
    id: UUID4
    symbol: str
    exchange: Optional[str]
    asset_class: Optional[str]


class CandleSchema(BaseModel):
    instrument_id: UUID4
    time: datetime
    tf: str
    open: float
    high: float
    low: float
    close: float
    volume: Optional[float]


class OrderRequestSchema(BaseModel):
    account_id: UUID4
    instrument_id: UUID4
    side: str
    type: str
    price: Optional[float]
    volume: float


class StrategySchema(BaseModel):
    id: Optional[UUID4]
    name: str
    owner_id: UUID4
    description: Optional[str]


class BacktestRequestSchema(BaseModel):
    strategy_version_id: UUID4
    params: Optional[Any] = {}


class JournalEntrySchema(BaseModel):
    id: Optional[UUID4]
    user_id: UUID4
    entry_type: str
    ref_id: Optional[UUID4]
    content: Any
    created_at: Optional[datetime]
