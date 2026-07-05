"""Simple DI container for wiring infrastructure components.

This is intentionally minimal: for production consider using a DI framework
or provider pattern (e.g., punq, injector, or FastAPI dependency_overrides).
"""
from __future__ import annotations

from typing import Dict

from trading_platform.infrastructure.db.session import create_engine, create_sessionmaker
from trading_platform.infrastructure.repositories.account_repository_sql import SqlAccountRepository
from trading_platform.infrastructure.repositories.order_repository_sql import SqlOrderRepository
from trading_platform.infrastructure.repositories.user_repository_sql import SqlUserRepository


def create_container() -> Dict[str, object]:
    engine = create_engine()
    SessionLocal = create_sessionmaker(engine)

    # repository factory: callers should create sessions from SessionLocal
    def order_repo_for_session(session):
        return SqlOrderRepository(session)

    def user_repo_for_session(session):
        return SqlUserRepository(session)

    def account_repo_for_session(session):
        return SqlAccountRepository(session)

    return {
        "engine": engine,
        "sessionmaker": SessionLocal,
        "order_repo_factory": order_repo_for_session,
        "user_repo_factory": user_repo_for_session,
        "account_repo_factory": account_repo_for_session,
    }
