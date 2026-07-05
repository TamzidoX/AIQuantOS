"""In-memory event bus for domain events."""

from typing import Any

from trading_platform.application.interfaces import EventBus
from trading_platform.core.logging import get_logger

logger = get_logger("events")


class InMemoryEventBus(EventBus):
    """Simple in-process event bus for Phase 1."""

    def __init__(self) -> None:
        self._handlers: dict[type, list[Any]] = {}

    def subscribe(self, event_type: type, handler: Any) -> None:
        """Register handler for event type."""
        self._handlers.setdefault(event_type, []).append(handler)

    async def publish(self, event: Any) -> None:
        """Dispatch event to registered handlers."""
        handlers = self._handlers.get(type(event), [])
        for handler in handlers:
            result = handler(event)
            if hasattr(result, "__await__"):
                await result
        logger.debug("Published event: %s", type(event).__name__)
