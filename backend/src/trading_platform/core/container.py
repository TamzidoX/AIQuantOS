"""Dependency injection container for wiring application services."""

from dataclasses import dataclass, field
from typing import Any

from fastapi import Request, WebSocket

from trading_platform.core.config import Settings, get_settings
from trading_platform.core.logging import get_logger
from trading_platform.infrastructure.content import InMemoryDeveloperProfileRepository


@dataclass
class Container:
    """Simple service locator / DI container for Phase 1 foundation."""

    settings: Settings = field(default_factory=get_settings)
    _services: dict[str, Any] = field(default_factory=dict, repr=False)

    def register(self, name: str, instance: Any) -> None:
        """Register a named service instance."""
        self._services[name] = instance

    def resolve(self, name: str) -> Any:
        """Resolve a registered service by name."""
        if name not in self._services:
            raise KeyError(f"Service not registered: {name}")
        return self._services[name]

    def has(self, name: str) -> bool:
        """Check whether a service is registered."""
        return name in self._services

    @property
    def logger(self) -> Any:
        """Return the platform logger."""
        return get_logger("app")


_DEFAULT_CONTAINER: Container | None = None


def get_container(request: Request | WebSocket | None = None) -> Container:
    """Return the application-scoped DI container for the current request, websocket, or app."""
    if request is not None:
        return request.app.state.container

    global _DEFAULT_CONTAINER
    if _DEFAULT_CONTAINER is None:
        _DEFAULT_CONTAINER = Container()
        _DEFAULT_CONTAINER.register("developer_profile_repository", InMemoryDeveloperProfileRepository())
    return _DEFAULT_CONTAINER


def get_container_dependency(request: Request) -> Container:
    """FastAPI dependency wrapper for the current request-scoped container."""
    return get_container(request)
