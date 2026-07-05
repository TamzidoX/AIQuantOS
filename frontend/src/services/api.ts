import type { HealthStatus, PlatformInfo } from "../types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

async function fetchJson<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`);
  if (!response.ok) {
    throw new Error(`API error: ${response.status}`);
  }
  return response.json() as Promise<T>;
}

export async function getHealth(): Promise<HealthStatus> {
  return fetchJson<HealthStatus>("/api/v1/health");
}

export async function getPlatformInfo(): Promise<PlatformInfo> {
  return fetchJson<PlatformInfo>("/api/v1/platform/info");
}
