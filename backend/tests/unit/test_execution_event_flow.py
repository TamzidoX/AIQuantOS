import pytest
from uuid import uuid4

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from trading_platform.application.handlers.trading import register_execution_event_handlers
from trading_platform.domain.events import OrderSubmitted, TradeExecuted
from trading_platform.infrastructure.events import InMemoryEventBus
from trading_platform.infrastructure.repositories.order_repository_sql import SqlOrderRepository
from trading_platform.models.base import Base
from trading_platform.models.core import Order as OrderModel
from trading_platform.core.container import Container
from trading_platform.core.config import Settings, get_settings
from trading_platform.risk import RiskManager
from trading_platform.execution import ExecutionEngine


class DummySettings(Settings):
    app_name: str = "Test Platform"
    app_env: str = "test"
    app_debug: bool = True
    database_url: str = "sqlite+aiosqlite:///:memory:"
    redis_url: str = "redis://localhost:6379/0"


@pytest.mark.asyncio
async def test_order_submitted_triggers_trade_execution_and_trade_event():
    DATABASE_URL = "sqlite+aiosqlite:///:memory:"
    engine = create_async_engine(DATABASE_URL, echo=False, future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    SessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    event_bus = InMemoryEventBus()
    test_container = Container()
    test_container.register("settings", DummySettings())
    test_container.register("event_bus", event_bus)
    test_container.register("sessionmaker", SessionLocal)
    def order_repo_factory(session: AsyncSession):
        return SqlOrderRepository(session)
    test_container.register("order_repo_factory", order_repo_factory)
    test_container.register("execution_engine", ExecutionEngine(test_container.resolve("settings"), RiskManager(test_container.resolve("settings"))))

    register_execution_event_handlers(test_container)

    async with SessionLocal() as session:
        order_id = uuid4()
        order = OrderModel(
            id=order_id,
            account_id=uuid4(),
            user_id=uuid4(),
            instrument_id=uuid4(),
            side="buy",
            type="market",
            price=100.0,
            volume=10.0,
            status="pending",
        )
        session.add(order)
        await session.commit()

    recorded_trade_event = None

    def trade_executed_handler(event: TradeExecuted) -> None:
        nonlocal recorded_trade_event
        recorded_trade_event = event

    event_bus.subscribe(TradeExecuted, trade_executed_handler)

    await event_bus.publish(OrderSubmitted(order_id=order_id, account_id=order.account_id, symbol=str(order.instrument_id)))

    async with SessionLocal() as session:
        repo = SqlOrderRepository(session)
        persisted_order = await repo.get_by_id(order_id)
        assert persisted_order is not None
        assert persisted_order.status == "submitted"

    assert recorded_trade_event is not None
    assert recorded_trade_event.order_id == order_id
    assert recorded_trade_event.fill_price == 100.0
    assert recorded_trade_event.fill_quantity == 10.0
