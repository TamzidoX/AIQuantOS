from __future__ import annotations

from datetime import datetime, UTC
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from trading_platform.application.interfaces import EventBus
from trading_platform.core.container import Container
from trading_platform.core.logging import get_logger
from trading_platform.domain.entities import Order, OrderStatus
from trading_platform.domain.events import OrderSubmitted, TradeExecuted
from trading_platform.infrastructure.repositories.order_repository_sql import SqlOrderRepository
from trading_platform.models.core import Trade

logger = get_logger("trading.handlers")


def register_execution_event_handlers(container: Container) -> None:
    """Register order execution event handlers on the application's event bus."""
    event_bus: EventBus = container.resolve("event_bus")
    event_bus.subscribe(OrderSubmitted, _make_order_submitted_handler(container))


def _make_order_submitted_handler(container: Container):
    async def handle_order_submitted(event: OrderSubmitted) -> None:
        """Process an OrderSubmitted event and persist the resulting trade."""
        try:
            sessionmaker = container.resolve("sessionmaker")
            order_repo_factory = container.resolve("order_repo_factory")
            execution_engine = container.resolve("execution_engine")
            event_bus: EventBus = container.resolve("event_bus")

            async with sessionmaker() as session:  # type: AsyncSession
                repository = order_repo_factory(session)
                order_model = await repository.get_by_id(event.order_id)
                if order_model is None:
                    logger.warning("Order not found for submitted event: %s", event.order_id)
                    return
                if order_model.status != "pending":
                    logger.info("Skipping execution for order %s with status %s", order_model.id, order_model.status)
                    return

                domain_order = Order(
                    id=order_model.id,
                    account_id=order_model.account_id,
                    symbol=str(order_model.instrument_id),
                    side=order_model.side,
                    order_type=order_model.type,
                    quantity=float(order_model.volume),
                    price=float(order_model.price) if order_model.price is not None else None,
                    status=OrderStatus.PENDING,
                    created_at=order_model.placed_at,
                )

                executed_order = await execution_engine.submit(domain_order)
                order_model.status = executed_order.status.value
                order_model.updated_at = datetime.now(UTC)

                trade = Trade(
                    id=uuid4(),
                    order_id=order_model.id,
                    position_id=None,
                    exec_price=float(executed_order.price or 0.0),
                    exec_volume=float(executed_order.quantity),
                    commission=None,
                    slippage=None,
                )
                session.add(trade)
                await session.commit()

                executed_event = TradeExecuted(
                    order_id=order_model.id,
                    fill_price=float(trade.exec_price),
                    fill_quantity=float(trade.exec_volume),
                )
                await event_bus.publish(executed_event)
                logger.info("Order %s executed and trade persisted", order_model.id)
        except Exception as exc:
            logger.exception("Failed to process OrderSubmitted event: %s", exc)

    return handle_order_submitted
