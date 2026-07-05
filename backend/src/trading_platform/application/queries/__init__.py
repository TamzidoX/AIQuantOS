"""CQRS query definitions."""

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class GetHealthQuery:
    """Query platform health status."""

    include_dependencies: bool = False


@dataclass(frozen=True, slots=True)
class GetOrderQuery:
    """Query a single order by ID."""

    order_id: UUID
