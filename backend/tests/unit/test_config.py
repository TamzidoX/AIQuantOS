"""Tests for core configuration."""

from pathlib import Path

import pytest

from trading_platform.core.config import Settings, TradingMode, get_settings


@pytest.fixture(autouse=True)
def clear_settings_cache() -> None:
    """Clear settings cache between tests."""
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


def test_default_trading_mode_is_paper() -> None:
    """Paper trading must be the default mode."""
    settings = Settings(_env_file=None)
    assert settings.trading_mode == TradingMode.PAPER
    assert settings.effective_trading_mode == TradingMode.PAPER
    assert settings.is_live_trading is False


def test_live_trading_requires_explicit_enable(monkeypatch: pytest.MonkeyPatch) -> None:
    """Live mode must not activate without LIVE_TRADING_ENABLED."""
    monkeypatch.setenv("TRADING_MODE", "live")
    monkeypatch.setenv("LIVE_TRADING_ENABLED", "false")
    settings = Settings(_env_file=None)
    assert settings.effective_trading_mode == TradingMode.PAPER

    monkeypatch.setenv("LIVE_TRADING_ENABLED", "true")
    monkeypatch.setenv("MT5_GATEWAY_URL", "http://localhost:5000")
    settings_enabled = Settings(_env_file=None)
    assert settings_enabled.effective_trading_mode == TradingMode.LIVE
    assert settings_enabled.is_live_trading is True


def test_live_trading_requires_mt5_runtime_configuration(monkeypatch: pytest.MonkeyPatch) -> None:
    """Live mode should fall back to paper when the MT5 runtime is not configured."""
    monkeypatch.setenv("TRADING_MODE", "live")
    monkeypatch.setenv("LIVE_TRADING_ENABLED", "true")
    monkeypatch.setenv("MT5_GATEWAY_URL", "")
    monkeypatch.setenv("MT5_TERMINAL_PATH", "")
    monkeypatch.setenv("MT5_WINE_BINARY", "")
    monkeypatch.setenv("MT5_ENABLED", "false")

    settings = Settings(_env_file=None)

    assert settings.effective_trading_mode == TradingMode.PAPER
    assert settings.is_live_trading is False
    assert settings.can_use_live_trading is False


def test_internal_mt5_gateway_is_used_when_runtime_is_local(monkeypatch: pytest.MonkeyPatch) -> None:
    """Local MT5 runtime should expose an internal gateway URL for server-side login."""
    monkeypatch.setenv("MT5_ENABLED", "true")
    monkeypatch.setenv("MT5_GATEWAY_URL", "")

    settings = Settings(_env_file=None)

    assert settings.effective_mt5_gateway_url == "http://127.0.0.1:8000/api/v1/mt5/gateway"


def test_settings_read_project_root_env_when_launched_from_backend_src(monkeypatch: pytest.MonkeyPatch) -> None:
    """The settings loader should read the workspace .env file even when the app is launched from backend/src."""
    project_root = Path(__file__).resolve().parents[3]
    monkeypatch.chdir(project_root / "backend" / "src")

    settings = Settings()

    assert settings.live_trading_enabled is True
    assert settings.trading_mode == TradingMode.LIVE
