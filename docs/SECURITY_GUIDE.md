# Security Guide

## Authentication

- JWT access tokens (HS256 or RS256 in production)
- Refresh token rotation stored in Redis
- Password hashing: bcrypt with work factor >= 12

## Authorization (RBAC)

| Role | Permissions |
|------|-------------|
| admin | Full platform + site content + user management |
| trader | Trade, view portfolio, configure strategies |
| viewer | Read-only dashboard |
| researcher | Backtest, replay; no live execution |

## Live Trading Safeguards

1. `LIVE_TRADING_ENABLED=false` in default install
2. `RiskManager.assert_live_trading_allowed()` on every live order
3. UI dual-confirmation dialog before enabling live mode
4. Audit log entry for every live enable/disable action
5. Kill switch API halts all execution immediately

## Secrets Management

- Bootstrap secrets in `.env` only (never committed)
- Broker credentials encrypted at rest (Fernet) in `broker_connections` table
- Gemini API key in environment; never logged

## API Security

- Rate limiting via Redis (60/min public, 300/min authenticated)
- CORS restricted per environment
- Input validation via Pydantic on all endpoints
- CSRF protection on cookie-based flows (Phase 2)
- HTTPS termination at Nginx in production

## Security Scanning

- `bandit` in CI for Python SAST
- Dependency audit via `pip audit` / Dependabot

## AI Safety

Gemini integration must never bypass risk engine or submit orders autonomously.
All AI outputs include non-guarantee disclaimer.
