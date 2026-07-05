"""Application service interfaces (ports)."""

from abc import ABC, abstractmethod
from typing import Any


class EventBus(ABC):
    """Port for publishing domain events."""

    @abstractmethod
    async def publish(self, event: Any) -> None:
        """Publish a domain event."""
