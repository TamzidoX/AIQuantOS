# Assumption Log

This document records the enterprise assumptions that guide design and implementation decisions for the Ultimate Enterprise AI Trading Platform.

## Environment
- Target Python compatibility: >=3.12. CI will validate both 3.12 and 3.14.
- Primary runtime environment: Docker Compose for local/dev; Kubernetes manifests deferred to Phase 5.
- The codebase is currently bootstrapped from `backend/src/trading_platform` and the frontend shell lives in `frontend/`.

## Datastores
- Primary relational database: PostgreSQL 16 in production.
- Phase 1 and fast developer workflows may use SQLite `aiosqlite` in-memory for tests.
- Redis is used for caching, rate limiting, pub/sub, and future event streaming.

## Trading Connectivity
- MT5 adapter is the primary broker integration for Forex/CFD.
- Live trading is disabled by default and gated by both `TRADING_MODE=live` and `LIVE_TRADING_ENABLED=true`.
- MT4 bridge is optional and will be implemented as a separate adapter or service in Phase 4.

## AI Integration
- Google Gemini is the primary LLM for Phase 4.
- AI modules may analyze market context, backtests, and journal entries, but must never execute trades or bypass risk controls.
- Gemini calls are rate-limited and filtered to avoid leaking sensitive account data.

## Security
- Secrets are loaded from environment variables or a secret store.
- Broker credentials may be stored encrypted in the `secrets` table.
- All sensitive operations require RBAC and JWT authentication in Phase 2.

## Operational
- Live trading requires explicit user intent and must be subject to extra authorization.
- Rate limits are enforced for external services and public API endpoints.
- Retry and error recovery are implemented at integration boundaries.

## Frontend UX
- The UI is a browser SPA with dockable panels and responsive behavior.
- No configuration files should require manual edits after installation.
- Developer page content must be editable from the browser admin interface.

## Current Codebase Assumptions
- Phase 1 uses an in-memory event bus (`InMemoryEventBus`) and paper trading endpoint behavior.
- `presentation/api/routes/trading.py` exposes trading endpoints under `/trading`, which should be unified under `/api/v1/trading` in Phase 2.
- Authentication endpoints are currently placeholders and will be implemented in Phase 2.
- The `core/container.py` service locator is the composition root for request-scoped dependencies.
- `backend/src/trading_platform/models/core.py` is the current source-of-truth for DB schema.

## Core Assumptions

| ID | Area | Assumption | Rationale | Impact |
|----|------|------------|-----------|--------|
| A-001 | Trading Mode | Paper trading is the default mode; live requires explicit enablement | Safety-first | Prevents accidental live orders |
| A-002 | Event Bus | In-memory bus in Phase 1; Redis Streams/Redis pubsub in Phase 3 | Incremental delivery | Enables fast iteration and later scale |
| A-003 | Auth | JWT + RBAC in Phase 2 | Enterprise security | User roles and session control |
| A-004 | Config | Post-install settings controlled through browser admin UI | User experience | No manual file editing after bootstrap |
| A-005 | Data | Market data cached in PostgreSQL; realtime via WebSocket | Performance | Supports analytics and dashboard updates |
| A-006 | Strategy Framework | Plugin architecture for strategy rules | Extensibility | Supports configurable indicators and SMC rules |
| A-007 | AI | Gemini adapter only; no direct trade execution | Compliance | Keeps AI advisory-only |
| A-008 | Risk | Every order validates through `RiskManager` before execution | Safety | Enforces firm risk controls |
| A-009 | Secrets | Broker credentials may use encrypted storage | Security | Protects sensitive broker data |
| A-010 | Monitoring | Health, readiness, and metrics enabled by Phase 3 | Operations | Improves observability |
| A-011 | Backtesting | Historical simulation on stored candle/tick data | Research | Supports replay and strategy development |
| A-012 | Journal | Trades automatically generate journal entries | Traceability | Meets audit requirements |
| A-013 | Notifications | In-app first, external channels Phase 5 | Scope control | Delivers value earlier |
| A-014 | Auth Implementation | `security.TokenService` reworked from placeholder to real JWT service in Phase 2 | Security | Eliminates unsafe token substitution |
| A-015 | User Ownership | Orders and accounts must be owned by authenticated user, not synthetic IDs | Integrity | Ensures auditability and proper access control |
| A-016 | Persistence | `platform_settings` persists browser runtime settings and developer page content | UX | Removes need for manual config file edits |
| A-017 | Schema Management | Alembic migrations required for Phase 2 schema evolution | Reliability | Prevents drift between models and database |

## Resolved Decisions

### Live vs Paper Execution

- All orders flow through `ExecutionEngine` and `RiskManager`.
- Live trading requires `TRADING_MODE=live` and `LIVE_TRADING_ENABLED=true`.
- Live execution is additionally gated by RBAC and explicit UI confirmation.

### Routing and API Structure

- The API contract is centered on `/api/v1`.
- Trading routes are expected under `/api/v1/trading`.
- WebSocket market streams use `/ws/market/{symbol}`.

### Database and Schema

- The database schema is based on SQLAlchemy models in `backend/src/trading_platform/models/core.py`.
- Phase 2 will add Alembic migrations to formalize schema management.

## Open Questions

| ID | Question | Phase |
|----|----------|-------|
| O-001 | Should SSO (Google/Azure) be supported in Phase 2? | Phase 2 |
| O-002 | Should journal screenshots use local storage or object storage (S3-compatible)? | Phase 4 |
| O-003 | Should broker credentials be user-specific or system-wide? | Phase 2 |
| O-004 | Should live trading require 2FA or multi-approval? | Phase 5 |

## Clarifications

- Minimal bootstrap `.env` keys: `DATABASE_URL`, `REDIS_URL`, `JWT_SECRET_KEY`, `ADMIN_EMAIL`.
- Default ports: API `8000`, frontend `3000`, Postgres `5432`, Redis `6379`.
- CI should enforce Black, Ruff, MyPy, and PyTest.
- Performance goals: API median response < 200ms, WS latency < 500ms on LAN.
- Backup policy: daily logical DB dump, 7-day hot retention, 365-day archive.

## Contact

- **Author:** Platform Architecture Team
- **Date:** 2026-07-01

