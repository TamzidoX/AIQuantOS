export interface HealthResponse {
  status: string;
  app_name: string;
  environment: string;
  trading_mode: string;
  live_trading_enabled: boolean;
}

export interface SystemInfo {
  app_name: string;
  version: string;
  environment: string;
  trading_mode: string;
  live_trading_enabled: boolean;
  developer: string;
  copyright: string;
  footer_link_url: string;
  login_panel_title?: string;
  login_panel_subtitle?: string;
  login_panel_badge?: string;
}

export async function fetchHealth(): Promise<HealthResponse> {
  const response = await fetch("/api/v1/health");
  if (!response.ok) {
    throw new Error(`Health check failed: ${response.status}`);
  }
  return response.json() as Promise<HealthResponse>;
}

export async function fetchSystemInfo(): Promise<SystemInfo> {
  const response = await fetch("/api/v1/system/info");
  if (!response.ok) {
    throw new Error(`System info failed: ${response.status}`);
  }
  return response.json() as Promise<SystemInfo>;
}
