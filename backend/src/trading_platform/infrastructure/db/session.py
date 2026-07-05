"""Async database session helpers."""
from __future__ import annotations

import os
from typing import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker


DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite+aiosqlite:///./dev.db")


def create_engine() -> AsyncEngine:
    return create_async_engine(DATABASE_URL, echo=False, future=True)


def create_sessionmaker(engine: AsyncEngine) -> sessionmaker:
    return sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def get_session() -> AsyncIterator[AsyncSession]:
    """Yield an `AsyncSession` for use in async contexts.

    Usage:
        async with get_session() as session:
            ...
    """
    engine = create_engine()
    SessionLocal = create_sessionmaker(engine)
    async with SessionLocal() as session:
        yield session
