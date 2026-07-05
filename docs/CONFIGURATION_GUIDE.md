# Configuration Guide

## Bootstrap (.env only)

Required at install time:

| Variable | Description |
|----------|-------------|
| DATABASE_URL | PostgreSQL connection string |
| REDIS_URL | Redis connection string |
| JWT_SECRET_KEY | Strong random secret |
| GEMINI_API_KEY | Optional; enables AI features |
| MT5_ENABLED | Optional; enable live MT5 adapter when set to `true` |
| MT5_TERMINAL_PATH | Optional; full path to the MT5 terminal executable in Wine |
| MT5_WINEPREFIX | Optional; Wine prefix used by the MT5 terminal |
| MT5_DATA_PATH | Optional; MT5 data folder path for terminal configuration |

## Browser-Configurable Settings

All other settings are managed via **Admin > Settings** in the browser:

- Trading mode defaults
- Risk limits (daily loss, max drawdown, exposure)
- Notification channels (Telegram, email, webhooks)
- MT5 broker connections
- Developer page content
- Theme defaults
- Log retention policy
- Sync intervals

Stored in `platform_settings` and `user_preferences` tables.

## Trading Modes

| Mode | Description | Default |
|------|-------------|---------|
| Paper | Simulated fills | **Yes** |
| Demo | Broker demo account | No |
| Research | Analysis only, no orders | No |
| Replay | Historical replay | No |
| Backtest | Bar replay simulation | No |
| Forward Test | Paper on live feed | No |
| Live | Real execution | **Disabled** |

Enabling live requires admin role, dual confirmation, and `LIVE_TRADING_ENABLED=true`.
