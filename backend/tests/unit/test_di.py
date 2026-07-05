"""Unit tests for DI container."""

from trading_platform.core.container import Container, get_container


def test_container_register_and_resolve() -> None:
    """Named service registration resolves correctly."""
    container = Container()
    container.register("broker", {"connected": True})
    assert container.resolve("broker") == {"connected": True}


def test_container_has_checks_registration() -> None:
    """Container tracks registered services."""
    container = Container()
    assert container.has("missing") is False
    container.register("cache", object())
    assert container.has("cache") is True


def test_get_container_returns_singleton() -> None:
    """Global container is cached."""
    first = get_container()
    second = get_container()
    assert first is second
