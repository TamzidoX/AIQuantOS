import { Panel } from "../components/Panel";

const DEFAULT_PANELS = [
  { title: "Price Chart", description: "Real-time candlestick chart" },
  { title: "Positions", description: "Open positions and P&L" },
  { title: "Watchlist", description: "Tracked symbols" },
  { title: "AI Insights", description: "Gemini-powered analysis" },
];

export function DashboardPage() {
  return (
    <div className="grid grid-cols-12 gap-4 p-6">
      {DEFAULT_PANELS.map((panel) => (
        <div key={panel.title} className="col-span-12 md:col-span-6 lg:col-span-3">
          <Panel title={panel.title}>
            <p className="text-sm text-[var(--color-text-secondary)]">{panel.description}</p>
            <p className="mt-2 text-xs text-[var(--color-text-secondary)] opacity-60">
              Dockable panel — full implementation in Phase 2
            </p>
          </Panel>
        </div>
      ))}
    </div>
  );
}
