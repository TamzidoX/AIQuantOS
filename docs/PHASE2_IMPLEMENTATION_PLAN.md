# Phase 2 Implementation Plan

## Overview

Phase 2 hardens the core platform by adding authentication, authorization, persistence, account management, runtime settings, and the browser-managed developer page content. The plan preserves Clean Architecture, SOLID, DDD, Dependency Injection, Repository Pattern, and Event Driven Architecture.

## Goals

- Implement enterprise-grade backend modules for auth, accounts, orders, platform settings, and developer content
- Persist user-scoped entities in PostgreSQL via async SQLAlchemy
- Add Alembic migrations for schema management
- Maintain paper trading as default and keep live trading disabled unless explicitly enabled
- Add unit and integration tests for all Phase 2 APIs and domain flows

## Module Boundaries

### `security`

Responsibilities:
- JWT access/refresh token issuance and validation
- Password hashing and verification
- Role-based authorization enforcement
- Auth dependencies for FastAPI
- Secure secret and key handling

Public Interfaces:
- `TokenService.create_access_token(subject, role)`
- `TokenService.create_refresh_token(subject)`
- `TokenService.validate_token(token)`
- `PasswordHasher.hash_password(password)`
- `PasswordHasher.verify_password(password, hash)`
- `get_current_user()` FastAPI dependency
- `require_role(role)` FastAPI dependency

### `accounts`

Responsibilities:
- Create and list trading accounts
- Load account metadata and sync state
- Enforce account ownership by authenticated user
- Support mode metadata (`paper`, `demo`, `live`)

Public Interfaces:
- `AccountRepository.get_by_user(user_id)`
- `AccountRepository.get_by_id(account_id)`
- `AccountRepository.save(account)`
- `AccountService.create_account(command)`
- `AccountService.list_accounts(user_id)`

### `orders`

Responsibilities:
- Validate order requests for authenticated users
- Persist orders and manage lifecycle status
- Emit domain events for order submission
- Keep live execution gated by explicit enablement

Public Interfaces:
- `OrderRepository.get_by_id(order_id)`
- `OrderRepository.save(order)`
- `OrderService.submit_order(command)`
- `OrderService.get_order(order_id, user_id)`

### `platform`

Responsibilities:
- Persist runtime platform settings
- Persist developer page content
- Audit setting and content updates
- Provide read/write API contract for browser configuration

Public Interfaces:
- `PlatformSettingsRepository.get(key)`
- `PlatformSettingsRepository.save(key, value)`
- `DeveloperContentRepository.get()`
- `DeveloperContentRepository.save(content)`
- `AuditLogRepository.log(actor_id, action, before, after)`

### `execution`

Responsibilities:
- Submit orders through the `ExecutionEngine`
- Gate live trading through settings and RBAC
- Persist pending orders and publish events
- Ensure order state changes are transactional

Public Interfaces:
- `ExecutionEngine.submit(order, user_id)`
- `ExecutionEngine.is_live_trading_allowed()`

### `risk`

Responsibilities:
- Validate orders before execution
- Enforce paper/live constraints
- Return approval or rejection reasons
- Support config-driven limits in Phase 2

Public Interfaces:
- `RiskManager.validate_order(quantity, notional)`
- `RiskManager.assert_live_trading_allowed()`

### `presentation`

Responsibilities:
- Define FastAPI routers and responses
- Map request schemas to commands/queries
- Resolve DI container services per request
- Translate domain errors into HTTP errors

Public Interfaces:
- `/api/v1/auth/*`
- `/api/v1/accounts/*`
- `/api/v1/orders/*`
- `/api/v1/platform/*`
- `/api/v1/admin/site-content/*`
- `/api/v1/trading/*`

## API Schema Definitions

### Auth Schemas

#### RegisterRequest
- `email: str`
- `password: str`
- `display_name: str | None`

#### TokenResponse
- `access_token: str`
- `refresh_token: str`
- `token_type: str = "bearer"`
- `expires_in: int`

#### UserProfileResponse
- `id: UUID`
- `email: str`
- `display_name: str | None`
- `is_active: bool`
- `roles: list[str]`

### Account Schemas

#### AccountCreateRequest
- `broker: str`
- `account_id: str`
- `currency: str | None`
- `mode: str` (`paper`, `demo`, `live`)

#### AccountResponse
- `id: UUID`
- `broker: str`
- `account_id: str`
- `currency: str | None`
- `mode: str`
- `live_enabled: bool`
- `last_sync: datetime | None`
- `account_metadata: dict[str, Any]`

#### PortfolioResponse
- `account_id: UUID`
- `cash: float`
- `equity: float`
- `positions: list[PositionSummary]`

#### PositionSummary
- `symbol: str`
- `volume: float`
- `average_price: float`
- `unrealized_pnl: float`

### Order Schemas

#### OrderRequest
- `account_id: UUID`
- `instrument_id: UUID`
- `side: str` (`buy`, `sell`)
- `type: str` (`market`, `limit`, `stop`)
- `price: float | None`
- `volume: float`

#### OrderResponse
- `order_id: UUID`
- `status: str`
- `trading_mode: str`
- `placed_at: datetime`

#### OrderDetailResponse
- `id: UUID`
- `account_id: UUID`
- `user_id: UUID`
- `instrument_id: UUID`
- `side: str`
- `type: str`
- `price: float | None`
- `volume: float`
- `status: str`
- `placed_at: datetime`
- `updated_at: datetime`

### Platform Schemas

#### SettingsResponse
- `trading_mode: str`
- `live_trading_enabled: bool`
- `risk_limit: float`
- `max_concurrent_trades: int`
- `max_symbol_exposure: float`

#### SettingsUpdateRequest
- `trading_mode: str`
- `live_trading_enabled: bool`
- `risk_limit: float`
- `max_concurrent_trades: int`
- `max_symbol_exposure: float`

### Developer Content Schemas

#### DeveloperContentResponse
- `content: str`
- `updated_at: datetime | None`

#### DeveloperContentUpdateRequest
- `content: str`

### Error Response
- `detail: str`
- `code: str`

## API Endpoint Map

### Auth
- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/refresh`
- `GET /api/v1/auth/me`

### Accounts
- `GET /api/v1/accounts`
- `POST /api/v1/accounts`
- `GET /api/v1/accounts/{account_id}`
- `GET /api/v1/accounts/{account_id}/portfolio`

### Orders
- `POST /api/v1/orders`
- `GET /api/v1/orders/{order_id}`

### Platform
- `GET /api/v1/platform/settings`
- `PUT /api/v1/platform/settings`

### Admin Content
- `GET /api/v1/admin/site-content/developer`
- `PUT /api/v1/admin/site-content/developer`

### Trading UI
- `GET /api/v1/trading/overview`
- `POST /api/v1/trading/settings`

## Test Scope

### Unit Tests

#### `security`
- password hashing and verification
- JWT creation, validation, expiration
- auth dependency behavior
- role enforcement

#### `accounts`
- create account command validation
- ownership enforcement
- repository save/load operations

#### `orders`
- order request validation
- risk manager rejection/approval
- order persistence behavior
- event publishing on submit

#### `platform`
- settings save and read
- developer content read/write
- audit log creation

#### `execution`
- `ExecutionEngine.submit` order state transition
- live trading guard behavior
- event emission

#### `risk`
- `validate_order` logic
- `assert_live_trading_allowed()` when settings disable live mode

### Integration Tests

#### Auth flow
- register user -> login -> refresh -> access protected endpoint

#### Account flow
- create account -> list accounts -> fetch account detail -> portfolio route

#### Order flow
- submit order with authenticated user -> order stored -> event handler executes trade
- reject order when risk limits fail

#### Platform flow
- read settings -> update settings -> persist changes
- read developer content -> update content -> persist changes

### Acceptance Tests

- Protected endpoints return 401 without JWT
- User cannot access another user's account or order
- Live trading submission fails unless `live_trading_enabled` is true and mode is not `paper`
- All Phase 2 APIs respond with correct error codes and schemas

## Phase 2 Tasks

1. Add `backend/src/trading_platform/security/jwt.py` and `password.py`
2. Add `backend/src/trading_platform/application/commands/auth.py` and `queries/auth.py`
3. Add `backend/src/trading_platform/infrastructure/repositories/user_repository_sql.py`
4. Add `backend/src/trading_platform/infrastructure/repositories/account_repository_sql.py`
5. Add `backend/src/trading_platform/infrastructure/repositories/order_repository_sql.py` enhancements if needed
6. Add `backend/src/trading_platform/application/services/account_service.py`
7. Add `backend/src/trading_platform/application/services/order_service.py`
8. Add `backend/src/trading_platform/application/services/platform_service.py`
9. Add `backend/src/trading_platform/presentation/api/routes/auth.py`
10. Add `backend/src/trading_platform/presentation/api/routes/accounts.py`
11. Add `backend/src/trading_platform/presentation/api/routes/orders.py`
12. Add `backend/src/trading_platform/presentation/api/routes/platform.py`
13. Add `backend/src/trading_platform/presentation/api/routes/admin.py`
14. Add `backend/src/trading_platform/presentation/api/routes/trading.py` enhancements
15. Add Alembic directory and initial migration script
16. Add tests under `backend/tests/unit/` and `backend/tests/integration/`
17. Update `docs/API_DESIGN.md` with finalized request/response schema examples
18. Update `docs/ARCHITECTURE.md` with service and data flow diagrams for Phase 2

## Delivery Checklist

- [ ] Auth service implemented with JWT and refresh tokens
- [ ] Account APIs implemented and secured
- [ ] Order placement flow implemented with ownership and event publishing
- [ ] Platform settings and developer content persist to DB
- [ ] Alembic migrations added and tested
- [ ] Unit and integration tests cover critical use cases
- [ ] Black, Ruff, MyPy pass for all modified files
- [ ] Documentation updated for architecture, API, and Phase 2 plan
- [ ] No placeholder or mock-only production code remains

---

*Document created 2026-07-03.*
