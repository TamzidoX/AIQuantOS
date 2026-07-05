-- Initial PostgreSQL schema for Phase 1
-- Note: UUID columns use `uuid` type; ensure `pgcrypto` or `uuid-ossp` if needed.

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email VARCHAR(320) UNIQUE NOT NULL,
  password_hash TEXT,
  display_name VARCHAR(200),
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE accounts (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  broker VARCHAR(200) NOT NULL,
  account_id VARCHAR(200) NOT NULL,
  currency VARCHAR(10),
  live_enabled BOOLEAN NOT NULL DEFAULT FALSE,
  mode VARCHAR(20) NOT NULL DEFAULT 'paper',
  last_sync TIMESTAMPTZ,
  account_metadata JSONB DEFAULT '{}'::jsonb,
  CONSTRAINT uq_accounts_broker_account UNIQUE (broker, account_id)
);

CREATE TABLE instruments (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  symbol VARCHAR(100) NOT NULL,
  exchange VARCHAR(100),
  asset_class VARCHAR(50),
  tick_size NUMERIC,
  tick_value NUMERIC,
  contract_spec JSONB DEFAULT '{}'::jsonb
);
CREATE UNIQUE INDEX uq_instruments_symbol_exchange ON instruments(symbol, exchange);

CREATE TABLE orders (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  account_id UUID NOT NULL REFERENCES accounts(id),
  user_id UUID NOT NULL REFERENCES users(id),
  instrument_id UUID NOT NULL REFERENCES instruments(id),
  side VARCHAR(10) NOT NULL,
  type VARCHAR(20) NOT NULL,
  price NUMERIC,
  volume NUMERIC NOT NULL,
  status VARCHAR(30) NOT NULL DEFAULT 'pending',
  placed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  meta JSONB DEFAULT '{}'::jsonb
);
CREATE INDEX ix_orders_account_status ON orders(account_id, status);
CREATE INDEX ix_orders_instrument_placed ON orders(instrument_id, placed_at);

CREATE TABLE trades (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  order_id UUID NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
  position_id UUID,
  exec_price NUMERIC NOT NULL,
  exec_volume NUMERIC NOT NULL,
  exec_time TIMESTAMPTZ NOT NULL DEFAULT now(),
  commission NUMERIC,
  slippage NUMERIC,
  meta JSONB DEFAULT '{}'::jsonb
);
CREATE INDEX ix_trades_exec_time ON trades(exec_time);

CREATE TABLE positions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  account_id UUID NOT NULL REFERENCES accounts(id),
  instrument_id UUID NOT NULL REFERENCES instruments(id),
  open_volume NUMERIC NOT NULL,
  avg_price NUMERIC NOT NULL,
  unrealized_pnl NUMERIC,
  opened_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  closed_at TIMESTAMPTZ
);
CREATE INDEX ix_positions_account_instrument ON positions(account_id, instrument_id);

CREATE TABLE strategies (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  name VARCHAR(200) NOT NULL,
  owner_id UUID NOT NULL REFERENCES users(id),
  description TEXT,
  is_active BOOLEAN DEFAULT FALSE,
  created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE strategy_versions (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  strategy_id UUID NOT NULL REFERENCES strategies(id),
  version INTEGER NOT NULL,
  artifact_ref VARCHAR(500),
  created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE backtest_runs (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  strategy_version_id UUID NOT NULL REFERENCES strategy_versions(id),
  user_id UUID NOT NULL REFERENCES users(id),
  params JSONB DEFAULT '{}'::jsonb,
  start_time TIMESTAMPTZ,
  end_time TIMESTAMPTZ,
  status VARCHAR(50) NOT NULL DEFAULT 'pending',
  result_summary JSONB DEFAULT '{}'::jsonb
);

CREATE TABLE journal_entries (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users(id),
  entry_type VARCHAR(50) NOT NULL,
  ref_id UUID,
  content JSONB DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE events (
  id BIGSERIAL PRIMARY KEY,
  aggregate_id UUID,
  aggregate_type VARCHAR(100),
  event_type VARCHAR(100) NOT NULL,
  created_at TIMESTAMPTZ DEFAULT now(),
  payload JSONB DEFAULT '{}'::jsonb
);

CREATE TABLE audit_log (
  id BIGSERIAL PRIMARY KEY,
  actor_id UUID,
  action VARCHAR(200) NOT NULL,
  resource VARCHAR(200),
  resource_id UUID,
  before JSONB DEFAULT '{}'::jsonb,
  after JSONB DEFAULT '{}'::jsonb,
  created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE secrets (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  owner_type VARCHAR(100) NOT NULL,
  owner_id UUID NOT NULL,
  name VARCHAR(200) NOT NULL,
  value BYTEA NOT NULL,
  created_at TIMESTAMPTZ DEFAULT now()
);
