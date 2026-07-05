"""Domain and application exception hierarchy."""


class TradingPlatformError(Exception):
    """Base exception for all platform errors."""

    def __init__(self, message: str, *, code: str = "PLATFORM_ERROR") -> None:
        self.message = message
        self.code = code
        super().__init__(message)


class ConfigurationError(TradingPlatformError):
    """Raised when configuration is invalid or incomplete."""

    def __init__(self, message: str) -> None:
        super().__init__(message, code="CONFIG_ERROR")


class LiveTradingDisabledError(TradingPlatformError):
    """Raised when live trading is attempted while disabled."""

    def __init__(self, message: str = "Live trading is disabled by default") -> None:
        super().__init__(message, code="LIVE_TRADING_DISABLED")


class ValidationError(TradingPlatformError):
    """Raised when input validation fails at domain level."""

    def __init__(self, message: str) -> None:
        super().__init__(message, code="VALIDATION_ERROR")
