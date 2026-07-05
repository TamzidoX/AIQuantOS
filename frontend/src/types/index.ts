export interface PlatformInfo {
  name: string;
  developer_name: string;
  footer_text: string;
  trading_mode: string;
  live_trading_enabled: boolean;
  live_trading_available: boolean;
}

export interface HealthStatus {
  status: string;
  version: string;
  timestamp: string;
  environment: string;
  trading_mode: string;
  live_trading_enabled: boolean;
}

export interface DashboardPanel {
  id: string;
  panel_type: string;
  title: string;
  x: number;
  y: number;
  width: number;
  height: number;
}
