# Architecture

## Goal

This architecture document defines the enterprise-grade structure for the Ultimate Enterprise AI Trading Platform. It is designed around modular backend services, a browser-based desktop-like frontend, and phased delivery of trading, strategy, risk, and AI capabilities.

## Layered Architecture

The platform follows Clean Architecture, Domain-Driven Design (DDD), and SOLID principles. Each layer is separated by clear boundaries and interacts through well-defined interfaces.

```mermaid
graph TB
    subgraph Presentation
        REST[FastAPI REST]
        WS[WebSocket Streams]
    end

    subgraph Application
        CMD[Commands]
        QRY[Queries]
        HND[Handlers]
    end

    subgraph Domain
        ENT[Entities]
        VO[Value Objects]
        EVT[Domain Events]
        REPO_IF[Repository Interfaces]
    end

    subgraph Infrastructure
        DB[(PostgreSQL)]
        REDIS[(Redis)]
        MT5[MT5 Adapter]
        GEMINI[Gemini AI]
        BUS[Event Bus]
    end

    REST --> HND
    WS --> HND
    HND --> CMD
    HND --> QRY
    CMD --> ENT
    QRY --> REPO_IF
    HND --> REPO_IF
    REPO_IF --> DB
    HND --> BUS
    BUS --> REDIS
    HND --> MT5
    HND --> GEMINI
```

## Layer Responsibilities

### Presentation Layer (`presentation/`)

- Exposes FastAPI REST endpoints under `/api/v1`
- Exposes WebSocket endpoints under `/ws`
- Contains request/response DTOs and dependency wiring
- Enforces validation, auth, and HTTP translation
- Does not contain business rules

### Application Layer (`application/`)

- Orchestrates use cases via command and query handlers
- Coordinates domain entities, repositories, and events
- Depends only on domain interfaces
- Implements CQRS for critical read/write flows

### Domain Layer (`domain/`)

- Defines business entities, value objects, domain events, and invariants
- Provides repository ports and event contracts
- Contains no infrastructure dependencies
- Enforces trading rules and safety policies

### Infrastructure Layer (`infrastructure/`)

- Implements persistence adapters and external service clients
- Contains async SQLAlchemy models and repository implementations
- Provides MT5 and Gemini adapter abstractions
- Includes event bus and service composition helpers

## Module Map

```mermaid
graph LR
    CORE[core] --> DATA[data]
    CORE --> STRAT[strategies]
    CORE --> AI[ai]
    DATA --> STRAT
    STRAT --> RISK[risk]
    RISK --> EXEC[execution]
    EXEC --> PORT[portfolio]
    ACC[accounts] --> PORT
    EXEC --> MT5[MT5]
    AI --> GEMINI[Gemini]
    EXEC --> EVT[events]
    BT[backtesting] --> STRAT
    MON[monitoring] --> EXEC
    DASH[dashboard] --> PORT
    NOTIF[notifications] --> EVT
    REP[reports] --> PORT
    SEC[security] --> CORE
```

| Module | Responsibility |
|--------|----------------|
| `core` | Config, DI container, logging, exceptions |
| `data` | Market data ingestion, OHLCV bars, tick normalization |
| `strategies` | Strategy definitions, signal generation |
| `ai` | Gemini-powered analysis and narrative |
| `risk` | Pre-trade validation, exposure and drawdown controls |
| `execution` | Order routing, paper/live switching |
| `backtesting` | Historical simulation and replay |
| `portfolio` | Positions, P&L, equity aggregation |
| `accounts` | Trading accounts and broker metadata |
| `monitoring` | Metrics, health probes, observability |
| `dashboard` | Workspace and panel layout configuration |
| `notifications` | Alerts and delivery channels |
| `reports` | Export and analytics reports |
| `security` | Authentication, authorization, token management |

## Module Interaction and Event Flows

### Core module interaction

```mermaid
graph LR
    API[FastAPI REST / WebSocket] -->|Uses| APP[Application Handlers]
    APP -->|Uses| DOM[Domain Entities & Ports]
    APP -->|Publishes| EVT[Event Bus]
    EVT -->|Dispatches| HANDLERS[Event Handlers]
    APP -->|Reads/Writes| DB[(PostgreSQL)]
    APP -->|Reads/Writes| REDIS[(Redis)]
    APP -->|Calls| MT5[MT5 Adapter]
    APP -->|Calls| GEM[Gemini AI]
    APP -->|Uses| AUTH[Security / JWT]
    HANDLERS -->|Updates| DB
    HANDLERS -->|Writes| JOURNAL[Trading Journal]
    HANDLERS -->|Sends| NOTIF[Notifications]
```

### Order lifecycle sequence

```mermaid
sequenceDiagram
    participant U as User
    participant API as FastAPI API
    participant CONT as DI Container
    participant EXEC as ExecutionEngine
    participant RISK as RiskManager
    participant REPO as OrderRepository
    participant BUS as EventBus
    participant HANDLER as OrderSubmittedHandler
    participant TRADE as TradeRepository
    participant JOUR as JournalService

    U->>API: POST /api/v1/trading/orders
    API->>CONT: resolve(sessionmaker, repositories, settings, event_bus)
    API->>RISK: validate_order()
    RISK-->>API: approved
    API->>EXEC: submit(order)
    EXEC->>REPO: persist pending order
    EXEC->>BUS: publish OrderSubmitted
    BUS->>HANDLER: dispatch event
    HANDLER->>REPO: load order by id
    HANDLER->>EXEC: execute order
    HANDLER->>TRADE: persist trade record
    HANDLER->>JOUR: create journal entry
    HANDLER->>BUS: publish TradeExecuted
    API-->>U: 201 Created
```

### Strategy evaluation flow

```mermaid
sequenceDiagram
    participant UI as Browser Client
    participant API as FastAPI API
    participant HANDLER as StrategyQueryHandler
    participant STRAT as StrategyEngine
    participant DATA as MarketDataRepository
    participant SCORE as SignalScoring

    UI->>API: GET /api/v1/trading/signals
    API->>HANDLER: handle(query)
    HANDLER->>DATA: fetch latest market snapshot
    HANDLER->>STRAT: evaluate(symbol, market_data)
    STRAT->>SCORE: calculate scores and confluence
    STRAT-->>HANDLER: signals
    HANDLER-->>API: response
    API-->>UI: signal payload
```

### AI analysis flow

```mermaid
sequenceDiagram
    participant UI as Browser Client
    participant API as FastAPI API
    participant HANDLER as AIAnalysisHandler
    participant GEM as Gemini Client
    participant RISK as RiskManager

    UI->>API: POST /api/v1/ai/analyze
    API->>HANDLER: handle(request)
    HANDLER->>RISK: sanitize context for safety
    HANDLER->>GEM: request analysis
    GEM-->>HANDLER: analysis output
    HANDLER-->>API: response
    API-->>UI: AI insights
```

### Runtime configuration flow

```mermaid
sequenceDiagram
    participant UI as Browser Client
    participant API as FastAPI API
    participant HANDLER as SettingsCommandHandler
    participant REPO as PlatformSettingsRepository
    participant AUDIT as AuditLogService

    UI->>API: PUT /api/v1/platform/settings
    API->>HANDLER: handle(command)
    HANDLER->>REPO: save settings
    HANDLER->>AUDIT: record change
    HANDLER-->>API: updated settings
    API-->>UI: confirmation
```

## Dependency Injection

```mermaid
sequenceDiagram
    participant App as FastAPI App
    participant C as Container
    participant S as Settings
    participant H as HealthQueryHandler

    App->>C: get_container()
    C->>S: get_settings()
    App->>H: Depends(get_health_handler)
    H->>C: settings, services
```

The `Container` in `core/container.py` is the composition root.

### Startup composition

- `settings` → application configuration
- `event_bus` → `InMemoryEventBus` in Phase 1
- `mt5` → mock adapter by default
- `gemini` → Gemini client adapter
- `engine`, `sessionmaker`, `order_repo_factory` → persistence wiring

## Event-Driven Flow

The platform uses domain events to decouple order submission from execution and downstream processing.

```mermaid
sequenceDiagram
    participant API
    participant Exec as ExecutionEngine
    participant Risk as RiskManager
    participant Repo as OrderRepository
    participant Bus as EventBus
    participant Trade as TradeRepository

    API->>Exec: submit(order)
    Exec->>Risk: validate_order()
    Risk-->>Exec: approved
    Exec->>Repo: persist order
    Exec->>Bus: publish(OrderSubmitted)
    Bus->>Trade: handle OrderSubmitted and persist trade
    Bus->>API: publish TradeExecuted
```

### Current Phase 1 flow

- `POST /api/v1/trading/orders` persists an order
- `OrderSubmitted` is published on `InMemoryEventBus`
- a handler executes the order and creates a `Trade`
- `TradeExecuted` is emitted for observability

## CQRS Pattern

| Operation | Type | Handler | Storage |
|-----------|------|---------|---------|
| Submit order | Command | `SubmitOrderHandler` | write DB |
| Get order | Query | `GetOrderHandler` | read DB |
| Portfolio summary | Query | `GetPortfolioHandler` | read DB/cache |
| Health check | Query | `HealthQueryHandler` | in-memory |

## Trading Mode Safety

```mermaid
flowchart TD
    A[Order Request] --> B{TRADING_MODE=live?}
    B -->|No| C[Paper Execution]
    B -->|Yes| D{LIVE_TRADING_ENABLED?}
    D -->|No| C
    D -->|Yes| E[Risk Checks]
    E --> F[Live MT5 Execution]
```

Safety is enforced by:

- `Settings.effective_trading_mode`
- `RiskManager.assert_live_trading_allowed()`
- `ExecutionEngine.submit()`

## Frontend Architecture

The browser SPA is designed to behave like a modern desktop application.

```mermaid
graph TB
    subgraph Browser SPA
        SHELL[App Shell]
        DOCK[Dockable Panel Manager]
        CHART[Chart Panel]
        ORD[Order Panel]
        POS[Positions Panel]
        AI_P[AI Insights Panel]
    end

    SHELL --> DOCK
    DOCK --> CHART
    DOCK --> ORD
    DOCK --> POS
    DOCK --> AI_P
    CHART --> WS
    ORD --> REST
    WS[WebSocket /ws/market]
    REST[REST /api/v1]
```

## Deployment Topology

```mermaid
graph TB
    NGINX[Nginx reverse proxy]
    FE[Frontend SPA]
    BE[Backend API]
    PG[(PostgreSQL)]
    RD[(Redis)]

    NGINX --> FE
    NGINX --> BE
    BE --> PG
    BE --> RD
```

## Security Architecture

- JWT authentication (Phase 2)
- RBAC: `admin`, `trader`, `viewer`, `researcher`
- Rate limiting via Redis
- CORS and validation enforced in presentation layer
- Secrets from env vars or secure storage

## Testing Strategy

| Level | Location | Scope |
|-------|----------|-------|
| Unit | `backend/tests/unit/` | Domain, config, risk, handlers |
| Integration | `backend/tests/integration/` | DB, Redis, API |
| E2E | `backend/tests/e2e/` | Full stack validation |

## Key Design Decisions

1. Async-first backend with FastAPI, async SQLAlchemy, and async Redis
2. Adapter pattern for MT5 and Gemini to enable mocks and live implementations
3. Immutable domain entities where possible
4. Default paper trading with explicit live enablement
5. Modular monolith architecture with clear phase boundaries

## Phase 2 Architecture Design

### Backend layer responsibilities

- Presentation: FastAPI routes, WebSocket handlers, input validation, auth enforcement, and HTTP translation
- Application: Command and query handlers, use-case orchestration, event publishing, and service coordination
- Domain: Business entities, repository ports, domain events, trading invariants, and risk policies
- Infrastructure: Database repositories, persistence adapters, authentication utilities, event bus, and external service clients

### Core Phase 2 modules

- `security`: JWT, password hashing, refresh tokens, role enforcement, auth dependencies
- `accounts`: account CRUD, broker metadata, mode switching, and user ownership
- `orders`: authenticated order placement, order state lifecycle, and event publication
- `platform`: runtime settings persistence, developer site content, and audit logging
- `execution`: `ExecutionEngine` with paper/live gating and domain event emission
- `risk`: pre-trade validation, live trading guard, and risk rejection semantics
- `presentation`: route composition, API contract, and dependency wiring
- `infrastructure`: SQLAlchemy session factory, repository adapters, event bus wiring, and external adapter stubs

### Domain event flow for Phase 2

```mermaid
sequenceDiagram
    participant API as FastAPI API
    participant AUTH as Auth Dependency
    participant CMD as Command Handler
    participant RISK as RiskManager
    participant EXEC as ExecutionEngine
    participant REPO as OrderRepository
    participant BUS as EventBus
    participant HANDLER as OrderSubmittedHandler
    participant TRADE as TradeRepository
    participant JOUR as JournalRepository

    API->>AUTH: validate JWT
    API->>CMD: submit order command
    CMD->>RISK: validate order
    RISK-->>CMD: approved
    CMD->>EXEC: submit(order)
    EXEC->>REPO: save pending order
    EXEC->>BUS: publish(OrderSubmitted)
    BUS->>HANDLER: dispatch event
    HANDLER->>TRADE: persist trade record
    HANDLER->>JOUR: record journal entry
    HANDLER->>BUS: publish(TradeExecuted)
    CMD-->>API: return order response
```

### Phase 2 data persistence strategy

- Use existing `models/core.py` as canonical schema model
- Persist user auth, account, order, instrument, strategy, and journal entities in PostgreSQL
- Store runtime settings and developer page content in `platform_settings`
- Keep `OrderSubmitted` event bus in-memory until Phase 3 Redis migration
- Add Alembic schema migration support for Phase 2

## Phase Overview

### Phase 1 - Foundation

- Core architecture, domain models, event flow, and developer profile API

### Phase 2 - Core Platform

- Auth, persistence, account management, runtime settings, and dockable browser shell

### Phase 3 - Market Data and Broker Sync

- MT5 integration, market data ingestion, Redis pub/sub, and monitoring

### Phase 4 - Strategies and AI

- Strategy plugin framework, multi-timeframe engine, backtesting, and Gemini analysis

### Phase 5 - Production and Operations

- Notifications, alerts, backup/rollback, Docker production deployment

### Phase 6 - Advanced Extensions

- SSO, advanced order types, multi-asset support, optional service decomposition


```mermaid
sequenceDiagram
    participant UI
    participant API
    participant Sync as AccountSyncService
    participant MT5

    UI->>API: Connect broker
    API->>MT5: authenticate
    MT5-->>Sync: account snapshot
    Sync->>API: persist + publish AccountSynced event
    API-->>UI: WebSocket update
```

### Multi-Timeframe Confluence Engine (Phase 4)

Aligns MN through M1 for trend, structure, momentum. Produces confluence score 0-100 before strategy signals reach risk engine.

### Strategy Plugin Framework (Phase 4)

Plug-in strategies with browser enable/configure/clone. Includes classical indicators and SMC analytical rule detectors.

### AI Module Boundaries (Phase 4)

Gemini provides summaries, explanations, parameter suggestions, journal analysis. Cannot submit orders or override risk.

### Automatic Trading Journal (Phase 4)

Captures entry, exit, strategy, risk/reward, slippage, commission, AI comments. Searchable from browser.

### Analytics and Reports (Phase 5)

Sharpe, Sortino, profit factor, heatmaps, PDF/Excel/CSV export via Plotly and report engine.

