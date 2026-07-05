# API Design

REST API (FastAPI) and WebSocket contracts for the AI Trading Platform.

**Base URL:** `/api/v1`  
**WebSocket Base:** `/ws`  
**Content-Type:** `application/json`  
**Auth:** Bearer JWT (Phase 2; unauthenticated for Phase 1 health endpoints)

## Authentication (Phase 2)

```
Authorization: Bearer <access_token>
```

| Endpoint | Method | Auth | Description |
|----------|--------|------|-------------|
| `/api/v1/auth/register` | POST | Public | Register user |
| `/api/v1/auth/login` | POST | Public | Login, return tokens |
| `/api/v1/auth/refresh` | POST | Refresh token | New access token |
| `/api/v1/auth/me` | GET | User | Current user profile |

---

## Phase 1 - Implemented

### Health

#### GET /api/v1/health

Platform health status.

**Response 200:**
```json
{
  "status": "healthy",
  "app_name": "AI Trading Platform",
  "environment": "development",
  "trading_mode": "paper",
  "live_trading_enabled": false,
  "dependencies": {
    "database": "not_checked",
    "redis": "not_checked"
  }
}
```

#### GET /api/v1/health/live

Kubernetes liveness probe.

**Response 200:**
```json
{ "status": "alive" }
```

#### GET /api/v1/health/ready

Kubernetes readiness probe.

**Response 200:**
```json
{ "status": "healthy", "ready": true }
```

### System

#### GET /api/v1/system/info

Non-sensitive system information.

**Response 200:**
```json
{
  "app_name": "AI Trading Platform",
  "version": "0.1.0",
  "environment": "development",
  "trading_mode": "paper",
  "live_trading_enabled": false,
  "mt5_enabled": false,
  "developer": "Tamzid Hossain Patowary",
  "copyright": "A Project by Tamzid Hossain Patowary"
}
```

### WebSocket

#### WS /ws/market/{symbol}

Real-time tick stream (mock in Phase 1).

**Path params:** `symbol` - e.g. EURUSD

**Message (server to client, JSON text):**
```json
{
  "symbol": "EURUSD",
  "bid": 1.1,
  "ask": 1.1002
}
```

**Interval:** 1 second (Phase 1 mock)

---

## Phase 2 - Planned REST

### Authentication

#### POST /api/v1/auth/register

Register a new user account.

**Request:**
```json
{
  "email": "user@example.com",
  "password": "StrongP@ssw0rd",
  "display_name": "Research Trader"
}
```

#### POST /api/v1/auth/login

Authenticate user and return JWT tokens.

**Response 200:**
```json
{
  "access_token": "eyJhbGci...",
  "token_type": "bearer",
  "expires_in": 3600
}
```

#### POST /api/v1/auth/refresh

Refresh an access token using a valid refresh token.

#### GET /api/v1/auth/me

Return the authenticated user profile.

### Accounts

#### GET /api/v1/accounts

List the current user's trading accounts.

#### POST /api/v1/accounts

Create a new paper or demo trading account.

**Request:**
```json
{
  "broker": "internal",
  "account_id": "paper-001",
  "currency": "USD",
  "mode": "paper"
}
```

#### GET /api/v1/accounts/{account_id}

Get account details and sync status.

#### GET /api/v1/accounts/{account_id}/portfolio

Return portfolio summary with positions for the specified account.

### Orders

#### POST /api/v1/orders

Submit an order under the current authenticated user.

**Request:**
```json
{
  "account_id": "uuid",
  "instrument_id": "uuid",
  "side": "buy",
  "type": "market",
  "price": null,
  "volume": 1.0
}
```

**Response 201:**
```json
{
  "order_id": "uuid",
  "status": "submitted",
  "trading_mode": "paper"
}
```

#### GET /api/v1/orders/{order_id}

Return order details, status, and audit metadata.

### Platform Settings

#### GET /api/v1/platform/settings

Return persisted runtime platform settings.

#### PUT /api/v1/platform/settings

Update runtime settings such as trading mode and risk limits.

**Request:**
```json
{
  "trading_mode": "paper",
  "live_trading_enabled": false,
  "risk_limit": 1000.0,
  "max_concurrent_trades": 3,
  "max_symbol_exposure": 0.2
}
```

### Admin - Site Content

#### GET /api/v1/admin/site-content/developer

Return the developer page content for the public site.

#### PUT /api/v1/admin/site-content/developer

Update the developer page content (admin only).

**Request:**
```json
{
  "content": "# Developer Biography\n..."
}
```

### Trading UI Support

#### GET /api/v1/trading/overview

Return the desktop shell trading overview with account summary, watchlist, and signals.

#### POST /api/v1/trading/settings

Persist browser-driven trading settings for the shell.

#### POST /api/v1/trading/orders

Place trading orders via the trading UI, mapped to the authenticated user.

---

## Phase 3 - Market Data

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/symbols` | GET | Search symbols |
| `/api/v1/symbols/{symbol}/bars` | GET | Historical OHLCV |
| `/api/v1/watchlists` | GET/POST | User watchlists |
| `/ws/market/{symbol}` | WS | Tick stream (auth required) |

---

## Phase 4 - Strategies and AI

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/strategies` | GET/POST | Strategy CRUD |
| `/api/v1/strategies/{id}/backtest` | POST | Run backtest |
| `/api/v1/ai/analyze` | POST | Gemini market analysis |

**POST /api/v1/ai/analyze:**
```json
{
  "symbol": "EURUSD",
  "context": "Recent bullish momentum on H4"
}
```

**Response 200:**
```json
{
  "symbol": "EURUSD",
  "analysis": "..."
}
```

---

## Error Response Format

All errors follow a consistent structure:

```json
{
  "detail": "Human-readable message",
  "code": "ERROR_CODE",
  "status": 400
}
```

| Code | HTTP | Description |
|------|------|-------------|
| VALIDATION_ERROR | 400 | Invalid input |
| UNAUTHORIZED | 401 | Missing/invalid token |
| FORBIDDEN | 403 | Insufficient permissions |
| NOT_FOUND | 404 | Resource not found |
| LIVE_TRADING_DISABLED | 403 | Live trading attempted while disabled |
| PLATFORM_ERROR | 500 | Internal error |

---

## Rate Limiting (Phase 2)

| Tier | Limit |
|------|-------|
| Public | 60 req/min |
| Authenticated | 300 req/min |
| WebSocket | 10 subscriptions/user |

---

## OpenAPI

FastAPI auto-generates OpenAPI docs:

- Swagger UI: `/docs`
- ReDoc: `/redoc`
- OpenAPI JSON: `/openapi.json`

## Extended API Surface (Phased)

### Broker Accounts (Phase 3)

| Method | Path | Description |
|--------|------|-------------|
| POST | /api/v1/brokers/connect | Connect MT5 account |
| GET | /api/v1/brokers/{id}/sync | Trigger manual re-sync |
| GET | /api/v1/brokers/{id}/symbols | Synced symbol list |

### Strategies (Phase 4)

| Method | Path | Description |
|--------|------|-------------|
| GET/POST | /api/v1/strategies | List/create strategies |
| POST | /api/v1/strategies/{id}/backtest | Run backtest |
| POST | /api/v1/strategies/{id}/clone | Clone configuration |

### Journal (Phase 4)

| Method | Path | Description |
|--------|------|-------------|
| GET | /api/v1/journal | Search journal entries |
| GET | /api/v1/journal/{id} | Entry detail |

### Analytics (Phase 5)

| Method | Path | Description |
|--------|------|-------------|
| GET | /api/v1/analytics/performance | Win rate, Sharpe, drawdown |
| GET | /api/v1/analytics/export/{format} | pdf, xlsx, csv |

### Settings (Phase 2)

| Method | Path | Description |
|--------|------|-------------|
| GET/PUT | /api/v1/admin/settings | Platform settings |
| GET/PUT | /api/v1/admin/site-content/developer | Developer page |

