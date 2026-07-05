"""Notification delivery module."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID, uuid4


class NotificationChannel(StrEnum):
    """Supported notification channels."""

    IN_APP = "in_app"
    EMAIL = "email"
    WEBHOOK = "webhook"


@dataclass
class Notification:
    """User notification record."""

    id: UUID
    user_id: UUID
    title: str
    body: str
    channel: NotificationChannel
    read: bool = False
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    @classmethod
    def create(
        cls,
        user_id: UUID,
        title: str,
        body: str,
        channel: NotificationChannel = NotificationChannel.IN_APP,
    ) -> "Notification":
        """Create a new notification."""
        return cls(id=uuid4(), user_id=user_id, title=title, body=body, channel=channel)
