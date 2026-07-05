"""Application configuration loaded from environment variables."""

from enum import StrEnum
from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class TradingMode(StrEnum):
    """Supported trading execution modes."""

    PAPER = "paper"
    LIVE = "live"


class Settings(BaseSettings):
    """Central application settings with safe defaults for paper trading."""

    model_config = SettingsConfigDict(
        env_file=[str(Path.cwd() / ".env"), str(Path(__file__).resolve().parents[4] / ".env")],
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = Field(default="AI Trading Platform", alias="APP_NAME")
    app_env: str = Field(default="development", alias="APP_ENV")
    app_debug: bool = Field(default=False, alias="APP_DEBUG")
    app_host: str = Field(default="0.0.0.0", alias="APP_HOST")
    app_port: int = Field(default=8000, alias="APP_PORT")

    trading_mode: TradingMode = Field(default=TradingMode.PAPER, alias="TRADING_MODE")
    live_trading_enabled: bool = Field(default=False, alias="LIVE_TRADING_ENABLED")

    database_url: str = Field(
        default="postgresql+asyncpg://trading:trading@localhost:5432/trading_platform",
        alias="DATABASE_URL",
    )
    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")

    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-2.0-flash", alias="GEMINI_MODEL")

    mt5_enabled: bool = Field(default=True, alias="MT5_ENABLED")
    mt5_server: str = Field(default="", alias="MT5_SERVER")
    mt5_login: str = Field(default="", alias="MT5_LOGIN")
    mt5_password: str = Field(default="", alias="MT5_PASSWORD")
    mt5_terminal_path: str = Field(default="", alias="MT5_TERMINAL_PATH")
    mt5_wine_prefix: str = Field(default="", alias="MT5_WINEPREFIX")
    mt5_wine_binary: str = Field(default="", alias="MT5_WINE_BINARY")
    mt5_data_path: str = Field(default="", alias="MT5_DATA_PATH")
    mt5_gateway_url: str = Field(default="", alias="MT5_GATEWAY_URL")
    mt5_gateway_api_key: str = Field(default="", alias="MT5_GATEWAY_API_KEY")
    mt5_connection_timeout_seconds: int = Field(default=60, alias="MT5_CONNECTION_TIMEOUT_SECONDS")
    mt5_initialize_retry_limit: int = Field(default=3, alias="MT5_INITIALIZE_RETRY_LIMIT")
    mt5_initialize_backoff_seconds: int = Field(default=2, alias="MT5_INITIALIZE_BACKOFF_SECONDS")
    mt5_monitor_interval: int = Field(default=10, alias="MT5_MONITOR_INTERVAL")

    jwt_secret_key: str = Field(default="change-me", alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    jwt_access_token_expire_minutes: int = Field(
        default=30,
        alias="JWT_ACCESS_TOKEN_EXPIRE_MINUTES",
    )

    cors_origins: list[str] = Field(
        default=["http://localhost:5173", "http://localhost:3000"],
        alias="CORS_ORIGINS",
    )

    developer_name: str = Field(
        default="Tamzid Hossain Patowary",
        alias="DEVELOPER_NAME",
    )
    developer_footer_text: str = Field(
        default="© A Project by Tamzid Hossain Patowary",
        alias="DEVELOPER_FOOTER_TEXT",
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        """Accept comma-separated CORS origins from environment."""
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def effective_mt5_gateway_url(self) -> str:
        """Return a usable MT5 gateway URL, defaulting to the built-in internal endpoint when local runtime is enabled."""
        if self.mt5_gateway_url.strip():
            return self.mt5_gateway_url.strip()
        if self.mt5_enabled or self.mt5_terminal_path.strip() or self.mt5_wine_binary.strip():
            return "http://127.0.0.1:8000/api/v1/mt5/gateway"
        return ""

    @property
    def has_mt5_runtime(self) -> bool:
        """True when the backend can reach a live MT5 gateway or local terminal runtime."""
        return bool(
            self.mt5_gateway_url.strip()
            or self.mt5_enabled
            or self.mt5_terminal_path.strip()
            or self.mt5_wine_binary.strip()
        )

    @property
    def can_use_live_trading(self) -> bool:
        """True only when live trading is enabled and the MT5 runtime is configured."""
        return self.live_trading_enabled and self.has_mt5_runtime

    @property
    def effective_trading_mode(self) -> TradingMode:
        """Return effective trading mode; live requires explicit enable flag and MT5 runtime."""
        if self.trading_mode == TradingMode.LIVE and self.can_use_live_trading:
            return TradingMode.LIVE
        return TradingMode.PAPER

    @property
    def is_live_trading(self) -> bool:
        """True only when live trading is explicitly enabled."""
        return self.effective_trading_mode == TradingMode.LIVE


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings singleton."""
    return Settings()
