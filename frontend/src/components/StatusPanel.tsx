import type { HealthResponse, SystemInfo } from "../api/client";

interface StatusPanelProps {
  health: HealthResponse;
  systemInfo: SystemInfo;
}

export function StatusPanel({ health, systemInfo }: StatusPanelProps) {
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <StatCard label="Status" value={health.status} highlight="green" />
      <StatCard label="Environment" value={health.environment} />
      <StatCard label="Trading Mode" value={health.trading_mode} highlight="blue" />
      <StatCard label="Version" value={systemInfo.version} />
    </div>
  );
}

function StatCard({
  label,
  value,
  highlight,
}: {
  label: string;
  value: string;
  highlight?: "green" | "blue";
}) {
  const colorClass =
    highlight === "green"
      ? "text-green-400"
      : highlight === "blue"
        ? "text-accent"
        : "text-white";

  return (
    <div className="rounded-lg border border-surface-border bg-surface-elevated p-4">
      <p className="text-xs uppercase tracking-wide text-gray-500">{label}</p>
      <p className={`mt-1 text-lg font-semibold capitalize ${colorClass}`}>{value}</p>
    </div>
  );
}
