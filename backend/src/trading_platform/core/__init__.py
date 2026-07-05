"""Core cross-cutting concerns: configuration, DI, logging, and shared types."""

from trading_platform.core.config import Settings, get_settings
from trading_platform.core.container import Container, get_container

__all__ = ["Settings", "get_settings", "Container", "get_container"]
