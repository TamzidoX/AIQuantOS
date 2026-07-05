# Database Schema

This document describes the Phase 1 and Phase 2 schema for the AI Trading Platform. The schema is derived from the source-of-truth models in `backend/src/trading_platform/models/core.py`.

## Entity Relationship Diagram

```mermaid
erDiagram
    users ||--o{ accounts : owns
    users ||--o{ orders : places
    users ||--o{ strategies : owns
    users ||--o{ backtest_runs : runs
    users ||--o{ journal_entries : writes
    users ||--o{ audit_log : records
    users ||--o{ secrets : owns

    accounts ||--o{ orders : contains
    accounts ||--o{ positions : holds
    accounts ||--o{ trades : executes
    accounts ||--o{ secrets : stores

    instruments ||--o{ candles : contains
    instruments ||--o{ ticks : contains
    instruments ||--o{ orders : referenced_by

    orders ||--o{ trades : fills
    strategies ||--o{ strategy_versions : versions
    strategy_versions ||--o{ strategy_configs : configs
    strategies ||--o{ backtest_runs : produces
```

## Core Tables

### users

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK | User identifier |
| email | VARCHAR(320) | UNIQUE, NOT NULL | Login email |
| password_hash | TEXT | NULL | Hashed password for local auth |
| display_name | VARCHAR(200) | NULL | Friendly user name |
| is_active | BOOLEAN | NOT NULL, DEFAULT true | Active account |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Created timestamp |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Updated timestamp |

**Indexes:** `users_email_idx` (unique)

### roles

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK, autoincrement | Role identifier |
| name | VARCHAR(50) | UNIQUE, NOT NULL | Role name |

### user_roles

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| user_id | UUID | PK, FK users(id) | User identifier |
| role_id | INTEGER | PK, FK roles(id) | Role identifier |

### accounts

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK | Trading account identifier |
| user_id | UUID | FK users(id), NOT NULL | Owner |
| broker | VARCHAR(200) | NOT NULL | Broker name |
| account_id | VARCHAR(200) | NOT NULL | Broker account identifier |
| currency | VARCHAR(10) | NULL | Account currency |
| live_enabled | BOOLEAN | NOT NULL, DEFAULT false | Broker live permission flag |
| mode | VARCHAR(20) | NOT NULL, DEFAULT 'paper' | Trading mode |
| last_sync | TIMESTAMPTZ | NULL | Last broker sync timestamp |
| account_metadata | JSON | NOT NULL, DEFAULT '{}' | Broker metadata and contract specs |

**Indexes:** `ix_accounts_user`, unique(`broker`, `account_id`)

### instruments

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK | Instrument identifier |
| symbol | VARCHAR(100) | NOT NULL | Symbol string |
| exchange | VARCHAR(100) | NULL | Exchange or provider |
| asset_class | VARCHAR(50) | NULL | Asset class |
| tick_size | NUMERIC | NULL | Tick size |
| tick_value | NUMERIC | NULL | Tick value |
| contract_spec | JSON | NOT NULL, DEFAULT '{}' | Contract metadata |

**Indexes:** unique(`symbol`, `exchange`)

### candles

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK, autoincrement | Candle row identifier |
| instrument_id | UUID | FK instruments(id), NOT NULL | Instrument |
| time | TIMESTAMPTZ | NOT NULL | Candle timestamp |
| tf | VARCHAR(10) | NOT NULL | Timeframe |
| open | NUMERIC | NOT NULL | Open price |
| high | NUMERIC | NOT NULL | High price |
| low | NUMERIC | NOT NULL | Low price |
| close | NUMERIC | NOT NULL | Close price |
| volume | NUMERIC | NULL | Volume |

**Indexes:** `ix_candles_instrument_tf_time`

### ticks

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK, autoincrement | Tick row identifier |
| instrument_id | UUID | FK instruments(id), NOT NULL | Instrument |
| time | TIMESTAMPTZ | NOT NULL | Tick timestamp |
| bid | NUMERIC | NULL | Bid price |
| ask | NUMERIC | NULL | Ask price |
| last | NUMERIC | NULL | Last price |
| volume | NUMERIC | NULL | Volume |

**Indexes:** `ix_ticks_instrument_time`

### orders

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK | Order identifier |
| account_id | UUID | FK accounts(id), NOT NULL | Trading account |
| user_id | UUID | FK users(id), NOT NULL | Creator |
| instrument_id | UUID | FK instruments(id), NOT NULL | Instrument |
| side | VARCHAR(10) | NOT NULL | buy or sell |
| type | VARCHAR(20) | NOT NULL | market, limit, stop |
| price | NUMERIC | NULL | Limit or stop price |
| volume | NUMERIC | NOT NULL | Order size |
| status | VARCHAR(30) | NOT NULL, DEFAULT 'pending' | Order lifecycle status |
| placed_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Creation timestamp |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Last update |
| meta | JSON | NOT NULL, DEFAULT '{}' | Order metadata |

**Indexes:** `ix_orders_account_status`, `ix_orders_instrument_placed`

### trades

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK | Trade identifier |
| order_id | UUID | FK orders(id), NOT NULL | Source order |
| position_id | UUID | FK positions(id), NULL | Related position |
| exec_price | NUMERIC | NOT NULL | Executed price |
| exec_volume | NUMERIC | NOT NULL | Executed quantity |
| exec_time | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Execution time |
| commission | NUMERIC | NULL | Commission charged |
| slippage | NUMERIC | NULL | Slippage observed |
| meta | JSON | NOT NULL, DEFAULT '{}' | Trade metadata |

**Indexes:** `ix_trades_exec_time`

### positions

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK | Position identifier |
| account_id | UUID | FK accounts(id), NOT NULL | Trading account |
| instrument_id | UUID | FK instruments(id), NOT NULL | Instrument |
| open_volume | NUMERIC | NOT NULL | Position size |
| avg_price | NUMERIC | NOT NULL | Average entry price |
| unrealized_pnl | NUMERIC | NULL | Unrealized profit/loss |
| opened_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Open time |
| closed_at | TIMESTAMPTZ | NULL | Close time |

**Indexes:** `ix_positions_account_instrument`

### strategies

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK | Strategy identifier |
| name | VARCHAR(200) | NOT NULL | Strategy name |
| owner_id | UUID | FK users(id), NOT NULL | Owner |
| description | TEXT | NULL | Strategy description |
| is_active | BOOLEAN | NOT NULL, DEFAULT false | Enabled flag |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Creation timestamp |

### strategy_versions

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK | Version identifier |
| strategy_id | UUID | FK strategies(id), NOT NULL | Parent strategy |
| version | INTEGER | NOT NULL | Version number |
| artifact_ref | VARCHAR(500) | NULL | Storage reference |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Version timestamp |

### strategy_configs

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK | Config identifier |
| strategy_version_id | UUID | FK strategy_versions(id), NOT NULL | Version |
| config | JSON | NOT NULL, DEFAULT '{}' | Configuration payload |

### backtest_runs

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK | Backtest run identifier |
| strategy_version_id | UUID | FK strategy_versions(id), NOT NULL | Strategy version |
| user_id | UUID | FK users(id), NOT NULL | Requestor |
| params | JSON | NOT NULL, DEFAULT '{}' | Run parameters |
| start_time | TIMESTAMPTZ | NULL | Start time |
| end_time | TIMESTAMPTZ | NULL | End time |
| status | VARCHAR(50) | NOT NULL, DEFAULT 'pending' | Run lifecycle status |
| result_summary | JSON | NOT NULL, DEFAULT '{}' | Results summary |

### journal_entries

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK | Journal entry identifier |
| user_id | UUID | FK users(id), NOT NULL | Creator |
| entry_type | VARCHAR(50) | NOT NULL | Entry type |
| ref_id | UUID | NULL | Related resource |
| content | JSON | NOT NULL, DEFAULT '{}' | Entry payload |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Creation timestamp |

### events

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK, autoincrement | Event identifier |
| aggregate_id | UUID | NULL | Aggregate identifier |
| aggregate_type | VARCHAR(100) | NULL | Aggregate type |
| event_type | VARCHAR(100) | NOT NULL | Event type |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Event timestamp |
| payload | JSON | NOT NULL, DEFAULT '{}' | Event data |

### secrets

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK | Secret identifier |
| owner_type | VARCHAR(100) | NOT NULL | Secret owner type |
| owner_id | UUID | NOT NULL | Owner identifier |
| name | VARCHAR(200) | NOT NULL | Secret name |
| value | TEXT | NOT NULL | Encrypted secret value |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Creation timestamp |

### platform_settings

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| key | VARCHAR(200) | PK | Setting key |
| value | JSON | NOT NULL, DEFAULT '{}' | Setting value |

### audit_log

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PK, autoincrement | Audit record identifier |
| actor_id | UUID | NULL | Acting user |
| action | VARCHAR(200) | NOT NULL | Action performed |
| resource | VARCHAR(200) | NULL | Resource type |
| resource_id | UUID | NULL | Resource identifier |
| before | JSON | NOT NULL, DEFAULT '{}' | Pre-change state |
| after | JSON | NOT NULL, DEFAULT '{}' | Post-change state |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Record timestamp |

## Notes

- The schema already supports broker account metadata, market data, strategy versioning, backtests, and journaling.
- Alembic migrations are planned for Phase 2.
- Future optimization can split read models into dedicated analytics tables or materialized views.
| user_id | UUID | FK users(id), NOT NULL | Recipient |
| title | VARCHAR(200) | NOT NULL | Title |
| body | TEXT | NOT NULL | Content |
| channel | VARCHAR(20) | NOT NULL, DEFAULT 'in_app' | Delivery channel |
| is_read | BOOLEAN | NOT NULL, DEFAULT false | Read flag |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Created |

### dashboard_layouts

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK | Layout ID |
| user_id | UUID | FK users(id), NOT NULL | Owner |
| name | VARCHAR(100) | NOT NULL | Layout name |
| theme | VARCHAR(20) | NOT NULL, DEFAULT 'dark' | UI theme |
| panels | JSONB | NOT NULL, DEFAULT '[]' | Panel configs |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Updated |

### site_content

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| key | VARCHAR(100) | PK | Content key (e.g. developer_page) |
| content | TEXT | NOT NULL | HTML/Markdown content |
| updated_by | UUID | FK users(id), NULL | Last editor |
| updated_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Updated |

**Seed data:** `developer_page` with Tamzid Hossain Patowary bio.

### audit_logs

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PK | Log ID |
| user_id | UUID | FK users(id), NULL | Actor |
| action | VARCHAR(100) | NOT NULL | Action name |
| resource_type | VARCHAR(50) | NOT NULL | Entity type |
| resource_id | UUID | NULL | Entity ID |
| metadata | JSONB | NOT NULL, DEFAULT '{}' | Context |
| created_at | TIMESTAMPTZ | NOT NULL, DEFAULT now() | Timestamp |

**Indexes:** `idx_audit_user_id`, `idx_audit_created_at`, `idx_audit_resource`

## Migration Strategy

1. Phase 2 Sprint 2.1: Enable Alembic, create initial migration
2. Seed script: default admin user, developer_page content, paper account
3. All migrations reversible with downgrade scripts
4. Use NUMERIC(18,8) for all financial values (no FLOAT)

## Redis Key Schema (Phase 2+)

| Key Pattern | Purpose | TTL |
|-------------|---------|-----|
| `session:{user_id}` | User session | 30m |
| `ratelimit:{ip}:{endpoint}` | Rate limiting | 1m |
| `tick:{symbol}` | Latest tick cache | 5s |
| `ws:sub:{connection_id}` | WebSocket subscriptions | Session |

## Extended Tables (Phase 2-5)

### broker_connections

Stores encrypted MT5/MT4 credentials and sync state.

| Column | Type | Description |
|--------|------|-------------|
| id | UUID PK | Connection ID |
| user_id | UUID FK | Owner |
| broker_type | VARCHAR | mt5, mt4_bridge |
| server | VARCHAR | Broker server |
| login | VARCHAR | Account login |
| password_enc | BYTEA | Fernet-encrypted password |
| last_sync_at | TIMESTAMPTZ | Last successful sync |
| sync_status | VARCHAR | ok, error, syncing |

### platform_settings

Key-value store for browser-administered configuration.

| Column | Type | Description |
|--------|------|-------------|
| key | VARCHAR PK | Setting key |
| value | JSONB | Setting value |
| updated_by | UUID FK | Admin user |
| updated_at | TIMESTAMPTZ | Last change |

### journal_entries

Automatic trading journal records.

| Column | Type | Description |
|--------|------|-------------|
| id | UUID PK | Entry ID |
| trade_id | UUID FK | Linked trade |
| strategy_id | UUID FK | Strategy used |
| entry_price | NUMERIC | Entry |
| exit_price | NUMERIC | Exit |
| r_multiple | NUMERIC | Risk/reward multiple |
| ai_comment | TEXT | Gemini analysis |
| screenshot_url | VARCHAR | Optional screenshot |
| notes | TEXT | User notes |
| created_at | TIMESTAMPTZ | Timestamp |

### strategy_configs

User-specific strategy parameter sets.

| Column | Type | Description |
|--------|------|-------------|
| id | UUID PK | Config ID |
| strategy_id | UUID FK | Base strategy |
| user_id | UUID FK | Owner |
| name | VARCHAR | Config name |
| parameters | JSONB | Indicator params |
| enabled | BOOLEAN | Active flag |

### workspaces

Multi-window browser desktop layouts.

| Column | Type | Description |
|--------|------|-------------|
| id | UUID PK | Workspace ID |
| user_id | UUID FK | Owner |
| name | VARCHAR | Workspace name |
| layout | JSONB | Dockable panel state |
| theme | VARCHAR | dark or light |

### risk_limits

Per-account or global risk configuration.

| Column | Type | Description |
|--------|------|-------------|
| id | UUID PK | Limit ID |
| account_id | UUID FK | Nullable for global |
| daily_loss_limit | NUMERIC | Max daily loss |
| max_drawdown_pct | NUMERIC | Drawdown guard |
| max_concurrent_trades | INT | Concurrent cap |
| max_symbol_exposure | NUMERIC | Per-symbol limit |

### ai_conversations

Persisted AI interaction history.

| Column | Type | Description |
|--------|------|-------------|
| id | UUID PK | Conversation ID |
| user_id | UUID FK | User |
| context_type | VARCHAR | journal, market, backtest |
| messages | JSONB | Message history |
| created_at | TIMESTAMPTZ | Started |

