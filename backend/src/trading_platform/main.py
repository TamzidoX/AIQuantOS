"""Application entry point."""

import uvicorn

from trading_platform.core.config import get_settings
from trading_platform.presentation.api import create_app

app = create_app()


def run() -> None:
    """Run the application with uvicorn."""
    settings = get_settings()
    uvicorn.run(
        "trading_platform.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.app_debug,
    )


if __name__ == "__main__":
    run()
