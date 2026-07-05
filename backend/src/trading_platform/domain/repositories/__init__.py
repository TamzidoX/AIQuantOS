"""Repository interfaces (ports) for persistence."""

from abc import ABC, abstractmethod
from typing import Any
from uuid import UUID

from trading_platform.domain.entities import DeveloperProfile, Order


class UserRepository(ABC):
    """Port for user persistence."""

    @abstractmethod
    async def get_by_id(self, user_id: UUID) -> Any | None:
        """Retrieve a user by ID."""

    @abstractmethod
    async def get_by_email(self, email: str) -> Any | None:
        """Retrieve a user by email address."""

    @abstractmethod
    async def save(self, user: Any) -> Any:
        """Persist a user."""


class AccountRepository(ABC):
    """Port for trading account persistence."""

    @abstractmethod
    async def get_by_user(self, user_id: UUID) -> list[Any]:
        """List accounts belonging to a user."""

    @abstractmethod
    async def get_by_id(self, account_id: UUID) -> Any | None:
        """Retrieve a trading account by ID."""

    @abstractmethod
    async def save(self, account: Any) -> Any:
        """Persist a trading account."""

    @abstractmethod
    async def delete(self, account_id: UUID) -> None:
        """Delete a trading account by ID."""


class BrokerConnectionRepository(ABC):
    """Port for broker connection persistence."""

    @abstractmethod
    async def get_by_id(self, broker_id: UUID) -> Any | None:
        """Retrieve a broker connection by ID."""

    @abstractmethod
    async def save(self, broker_connection: Any) -> Any:
        """Persist a broker connection."""


class OrderRepository(ABC):
    """Port for order persistence."""

    @abstractmethod
    async def save(self, order: Order) -> Order:
        """Persist an order."""

    @abstractmethod
    async def get_by_id(self, order_id: UUID) -> Order | None:
        """Retrieve order by identifier."""


class PlatformSettingsRepository(ABC):
    """Port for runtime platform settings storage."""

    @abstractmethod
    async def get(self, key: str) -> Any | None:
        """Get a persisted platform setting value."""

    @abstractmethod
    async def save(self, key: str, value: Any) -> Any:
        """Save a platform setting value."""


class AuditLogRepository(ABC):
    """Port for storing audit log records."""

    @abstractmethod
    async def log(
        self,
        actor_id: UUID | None,
        action: str,
        resource: str | None,
        resource_id: UUID | None,
        before: Any = None,
        after: Any = None,
    ) -> Any:
        """Create a new audit log entry."""

    @abstractmethod
    async def list(self, limit: int = 50) -> list[Any]:
        """List recent audit log entries."""


class DeveloperProfileRepository(ABC):
    """Port for editable developer profile content."""

    @abstractmethod
    async def get_profile(self) -> DeveloperProfile:
        """Read the current developer profile."""

    @abstractmethod
    async def save_profile(self, profile: DeveloperProfile) -> DeveloperProfile:
        """Persist an updated developer profile."""
