export interface StrategyCatalogItem {
  name: string;
  enabled: boolean;
  parameters: Record<string, number>;
}

export interface StrategyCatalogResponse {
  strategies: StrategyCatalogItem[];
}

export interface TradingOverviewResponse {
  mode: string;
  account: {
    balance: number;
    equity: number;
    margin: number;
    free_margin: number;
    leverage: number;
  };
  positions: Array<{ symbol: string; side: string; volume: number; pnl: number }>;
  watchlist: Array<{ symbol: string; price: number; change: number }>;
  signals: Array<{ symbol: string; direction: string; confidence: number; reason: string }>;
}

export interface AiInsightsResponse {
  summary: string;
  risk_note: string;
  suggested_actions: string[];
}

export interface MonitoringHealthResponse {
  status: string;
  services: Record<string, string>;
}

export interface PerformanceMetricsResponse {
  win_rate: number;
  profit_factor: number;
  max_drawdown: number;
  sharpe_ratio: number;
  sortino_ratio: number;
  strategy_comparison: Array<{ name: string; win_rate: number; profit_factor: number }>;
}

export interface JournalEntry {
  id: string;
  timestamp: string;
  symbol: string;
  strategy: string;
  pnl: number;
  notes: string;
}

export interface TradingJournalResponse {
  entries: JournalEntry[];
  total: number;
}

export interface RuntimeSettingsResponse {
  trading_mode: string;
  live_trading_enabled: boolean;
  risk_limit: number;
  max_concurrent_trades: number;
  max_symbol_exposure: number;
  ai_provider: string;
  ai_api_key: string;
  ai_base_url: string;
  ai_model: string;
  ai_enabled: boolean;
}

export async function fetchStrategies(): Promise<StrategyCatalogResponse> {
  const response = await fetch("/api/v1/trading/strategies");
  if (!response.ok) {
    throw new Error(`Strategy catalog failed: ${response.status}`);
  }
  return response.json() as Promise<StrategyCatalogResponse>;
}

export async function fetchTradingOverview(): Promise<TradingOverviewResponse> {
  const response = await fetch("/api/v1/trading/overview");
  if (!response.ok) {
    throw new Error(`Trading overview failed: ${response.status}`);
  }
  return response.json() as Promise<TradingOverviewResponse>;
}

export async function fetchAiInsights(): Promise<AiInsightsResponse> {
  const response = await fetch("/api/v1/ai/insights");
  if (!response.ok) {
    throw new Error(`AI insights failed: ${response.status}`);
  }
  return response.json() as Promise<AiInsightsResponse>;
}

export async function fetchMonitoringHealth(): Promise<MonitoringHealthResponse> {
  const response = await fetch("/api/v1/monitoring/health");
  if (!response.ok) {
    throw new Error(`Monitoring health failed: ${response.status}`);
  }
  return response.json() as Promise<MonitoringHealthResponse>;
}

export async function fetchPerformanceMetrics(): Promise<PerformanceMetricsResponse> {
  const response = await fetch("/api/v1/trading/analytics/performance");
  if (!response.ok) {
    throw new Error(`Performance metrics failed: ${response.status}`);
  }
  return response.json() as Promise<PerformanceMetricsResponse>;
}

export async function fetchTradingJournal(query = ""): Promise<TradingJournalResponse> {
  const response = await fetch(`/api/v1/trading/journal${query ? `?q=${encodeURIComponent(query)}` : ""}`);
  if (!response.ok) {
    throw new Error(`Trading journal failed: ${response.status}`);
  }
  return response.json() as Promise<TradingJournalResponse>;
}

export async function fetchRuntimeSettings(): Promise<RuntimeSettingsResponse> {
  const response = await fetch("/api/v1/trading/settings");
  if (!response.ok) {
    throw new Error(`Runtime settings failed: ${response.status}`);
  }
  return response.json() as Promise<RuntimeSettingsResponse>;
}

export async function updateStrategySettings(payload: { name: string; enabled: boolean; parameters: Record<string, number> }): Promise<StrategyCatalogResponse> {
  const response = await fetch("/api/v1/trading/strategies", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new Error(`Strategy update failed: ${response.status}`);
  }
  return response.json() as Promise<StrategyCatalogResponse>;
}

export async function updateRuntimeSettings(payload: RuntimeSettingsResponse): Promise<RuntimeSettingsResponse> {
  const response = await fetch("/api/v1/trading/settings", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new Error(`Settings update failed: ${response.status}`);
  }
  return response.json() as Promise<RuntimeSettingsResponse>;
}

export async function runRiskCheck(quantity: number, notional: number): Promise<{ approved: boolean; reason: string }> {
  const response = await fetch("/api/v1/trading/risk/check", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ quantity, notional }),
  });
  if (!response.ok) {
    throw new Error(`Risk check failed: ${response.status}`);
  }
  return response.json() as Promise<{ approved: boolean; reason: string }>;
}
