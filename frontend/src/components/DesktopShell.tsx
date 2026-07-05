import { useEffect, useState } from "react";
import {
  fetchRuntimeSettings,
  fetchStrategies,
  fetchTradingOverview,
  runRiskCheck,
  updateRuntimeSettings,
  updateStrategySettings,
  type RuntimeSettingsResponse,
  type TradingOverviewResponse,
} from "../api/trading";

interface DesktopShellProps {
  displayName?: string;
}

export function DesktopShell({ displayName = "Trader" }: DesktopShellProps) {
  const [strategies, setStrategies] = useState<Array<{ name: string; enabled: boolean; parameters: Record<string, number> }>>([]);
  const [overview, setOverview] = useState<TradingOverviewResponse | null>(null);
  const [settings, setSettings] = useState<RuntimeSettingsResponse | null>(null);
  const [riskResult, setRiskResult] = useState<{ approved: boolean; reason: string } | null>(null);
  const [riskLoading, setRiskLoading] = useState(false);
  const [settingsSaving, setSettingsSaving] = useState(false);


  useEffect(() => {
    void fetchStrategies()
      .then((data) => setStrategies(data.strategies))
      .catch(() => setStrategies([]));
  }, []);

  useEffect(() => {
    void fetchTradingOverview()
      .then(setOverview)
      .catch(() => setOverview(null));
  }, []);

  useEffect(() => {
    void fetchRuntimeSettings().then(setSettings).catch(() => setSettings(null));
  }, []);

  useEffect(() => {
    setRiskLoading(true);
    void runRiskCheck(1, 1000)
      .then(setRiskResult)
      .finally(() => setRiskLoading(false));
  }, []);

  const handleStrategyToggle = async (strategyName: string, enabled: boolean) => {
    const updated = await updateStrategySettings({ name: strategyName, enabled, parameters: { fast: 12, slow: 26 } });
    setStrategies(updated.strategies);
  };

  const handleSettingsSave = async () => {
    if (!settings) {
      return;
    }
    setSettingsSaving(true);
    try {
      const saved = await updateRuntimeSettings(settings);
      setSettings(saved);
    } finally {
      setSettingsSaving(false);
    }
  };

  return (
    <div className="min-h-screen bg-[radial-gradient(circle_at_top_left,_rgba(34,211,238,0.12),_transparent_30%),linear-gradient(135deg,_#020617_0%,_#0f172a_100%)] text-slate-100">
      <div className="border-b border-slate-800/80 bg-slate-900/70 px-4 py-4 backdrop-blur sm:px-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.3em] text-slate-400">Operations</p>
            <h2 className="text-xl font-semibold text-white">Dashboard</h2>
          </div>
          <div className="rounded-full border border-slate-700 bg-slate-950/80 px-3 py-1 text-sm text-slate-300">
            {overview?.mode === "live" ? "Live mode" : "Paper mode"}
          </div>
        </div>
      </div>

      <div className="space-y-4 p-4 sm:p-6">
        <section className="overflow-hidden rounded-[1.5rem] border border-slate-800/80 bg-slate-900/75 p-4 shadow-[0_20px_80px_rgba(2,6,23,0.45)] sm:p-6">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
            <div className="max-w-2xl">
              <p className="text-xs font-semibold uppercase tracking-[0.3em] text-sky-300">Welcome back</p>
              <h3 className="mt-2 text-2xl font-semibold text-white sm:text-3xl">{displayName}</h3>
              <p className="mt-2 text-sm leading-6 text-slate-400 sm:text-[0.95rem]">
                Your workspace is ready for account monitoring, strategy review, and execution control.
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <span className="rounded-full border border-slate-700 bg-slate-950/80 px-3 py-1 text-sm text-slate-300">Realtime overview</span>
              <span className="rounded-full border border-slate-700 bg-slate-950/80 px-3 py-1 text-sm text-slate-300">Minimal control</span>
            </div>
          </div>
        </section>

        <div className="grid gap-4 xl:grid-cols-[1.15fr_0.85fr]">
          <section className="rounded-[1.4rem] border border-slate-800/80 bg-slate-900/75 p-4 shadow-[0_16px_60px_rgba(2,6,23,0.3)] sm:p-5">
            <div className="mb-4 flex items-center justify-between">
              <div>
                <h3 className="text-lg font-semibold text-white">Account overview</h3>
                <p className="text-sm text-slate-400">Balance, equity, and margin at a glance</p>
              </div>
              <div className="rounded-full border border-slate-700 bg-slate-950/80 px-3 py-1 text-xs font-semibold uppercase tracking-[0.25em] text-slate-300">
                Summary
              </div>
            </div>

            <div className="grid gap-3 md:grid-cols-3">
              <div className="rounded-2xl border border-slate-800/80 bg-slate-950/70 p-4">
                <p className="text-sm text-slate-400">Balance</p>
                <p className="mt-2 text-xl font-semibold text-white">{overview ? `$${overview.account.balance.toFixed(2)}` : "—"}</p>
              </div>
              <div className="rounded-2xl border border-slate-800/80 bg-slate-950/70 p-4">
                <p className="text-sm text-slate-400">Equity</p>
                <p className="mt-2 text-xl font-semibold text-white">{overview ? `$${overview.account.equity.toFixed(2)}` : "—"}</p>
              </div>
              <div className="rounded-2xl border border-slate-800/80 bg-slate-950/70 p-4">
                <p className="text-sm text-slate-400">Free margin</p>
                <p className="mt-2 text-xl font-semibold text-white">{overview ? `$${overview.account.free_margin.toFixed(2)}` : "—"}</p>
              </div>
            </div>

            <div className="mt-4 rounded-2xl border border-slate-800/80 bg-slate-950/70 p-4">
              <div className="flex items-center justify-between gap-3">
                <div>
                  <h4 className="font-semibold text-white">Workspace health</h4>
                  <p className="mt-1 text-sm text-slate-400">A simple snapshot of your trading setup and current readiness.</p>
                </div>
                <div className="rounded-full bg-emerald-500/10 px-3 py-1 text-sm font-medium text-emerald-300">
                  Stable
                </div>
              </div>
            </div>
          </section>

          <aside className="space-y-4 rounded-[1.4rem] border border-slate-800/80 bg-slate-900/75 p-4 shadow-[0_16px_60px_rgba(2,6,23,0.3)] sm:p-5">
            <div className="rounded-2xl border border-slate-800/80 bg-slate-950/70 p-4">
              <p className="text-sm text-slate-400">Trading mode</p>
              <p className="mt-1 font-semibold text-white">{overview?.mode === "live" ? "Live trading" : "Paper trading"}</p>
            </div>
            <div className="rounded-2xl border border-slate-800/80 bg-slate-950/70 p-4">
              <p className="text-sm text-slate-400">Execution access</p>
              <p className="mt-1 font-semibold text-white">Backend gated</p>
              <p className="mt-2 text-sm leading-6 text-slate-400">Live login requires MT5 gateway access or a server-side terminal runtime.</p>
            </div>
            <div className="rounded-2xl border border-slate-800/80 bg-slate-950/70 p-4">
              <p className="text-sm text-slate-400">Risk check</p>
              <p className="mt-1 font-semibold text-white">{riskLoading ? "Checking..." : riskResult?.approved ? "Approved" : "Blocked"}</p>
              <p className="mt-2 text-sm text-slate-400">{riskResult?.reason || "Awaiting evaluation"}</p>
            </div>
          </aside>
        </div>

        <section className="rounded-[1.4rem] border border-slate-800/80 bg-slate-900/75 p-4 shadow-[0_16px_60px_rgba(2,6,23,0.3)] sm:p-5">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h3 className="text-lg font-semibold text-white">Market pulse</h3>
              <p className="text-sm text-slate-400">A compact view of current signal momentum</p>
            </div>
            <div className="rounded-full border border-slate-700 bg-slate-950/80 px-3 py-1 text-xs font-semibold uppercase tracking-[0.25em] text-slate-300">
              Live context
            </div>
          </div>

          <div className="grid gap-4 lg:grid-cols-[1.1fr_0.9fr]">
            <div className="rounded-2xl border border-slate-800/80 bg-slate-950/70 p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-slate-400">EUR/USD</p>
                  <p className="mt-1 text-xl font-semibold text-white">+0.42%</p>
                </div>
                <div className="rounded-full bg-emerald-500/10 px-3 py-1 text-sm font-medium text-emerald-300">
                  Bullish
                </div>
              </div>
              <svg viewBox="0 0 220 70" className="mt-4 h-24 w-full" aria-label="Market trend preview">
                <path d="M0 55 C25 42, 40 48, 60 34 S95 18, 120 30 S160 44, 180 24 S210 8, 220 12" fill="none" stroke="#38bdf8" strokeWidth="3" strokeLinecap="round" />
              </svg>
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <div className="rounded-2xl border border-slate-800/80 bg-slate-950/70 p-4">
                <p className="text-sm text-slate-400">Risk appetite</p>
                <p className="mt-2 text-lg font-semibold text-white">Balanced</p>
              </div>
              <div className="rounded-2xl border border-slate-800/80 bg-slate-950/70 p-4">
                <p className="text-sm text-slate-400">Volume</p>
                <p className="mt-2 text-lg font-semibold text-white">Stable</p>
              </div>
              <div className="rounded-2xl border border-slate-800/80 bg-slate-950/70 p-4">
                <p className="text-sm text-slate-400">Spread</p>
                <p className="mt-2 text-lg font-semibold text-white">Tight</p>
              </div>
              <div className="rounded-2xl border border-slate-800/80 bg-slate-950/70 p-4">
                <p className="text-sm text-slate-400">Momentum</p>
                <p className="mt-2 text-lg font-semibold text-white">Positive</p>
              </div>
            </div>
          </div>
        </section>

        <section className="grid gap-4 lg:grid-cols-[0.95fr_1.05fr]">
          <div className="rounded-[1.4rem] border border-slate-800/80 bg-slate-900/75 p-4 shadow-[0_16px_60px_rgba(2,6,23,0.3)] sm:p-5">
            <div className="mb-4 flex items-center justify-between">
              <div>
                <h3 className="text-lg font-semibold text-white">Strategy catalog</h3>
                <p className="text-sm text-slate-400">Quick controls for active strategies</p>
              </div>
            </div>
            <div className="space-y-2">
              {strategies.slice(0, 4).map((strategy) => (
                <button
                  key={strategy.name}
                  className="flex w-full items-center justify-between rounded-2xl border border-slate-800/80 bg-slate-950/70 px-3 py-3 text-sm text-left transition hover:border-slate-700 hover:bg-slate-900"
                  onClick={() => void handleStrategyToggle(strategy.name, !strategy.enabled)}
                >
                  <span className="font-medium text-white">{strategy.name}</span>
                  <span className={strategy.enabled ? "text-emerald-400" : "text-slate-500"}>
                    {strategy.enabled ? "ON" : "OFF"}
                  </span>
                </button>
              ))}
            </div>
          </div>

          <div className="rounded-[1.4rem] border border-slate-800/80 bg-slate-900/75 p-4 shadow-[0_16px_60px_rgba(2,6,23,0.3)] sm:p-5">
            <div className="mb-4 flex items-center justify-between">
              <div>
                <h3 className="text-lg font-semibold text-white">Workspace settings</h3>
                <p className="text-sm text-slate-400">Adjust your preferred trading mode</p>
              </div>
            </div>
            <div className="space-y-3 text-sm">
              <label className="flex items-center justify-between gap-3 rounded-2xl border border-slate-800/80 bg-slate-950/70 px-3 py-3">
                <span className="text-slate-300">Mode</span>
                <select
                  className="rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-white outline-none"
                  value={settings?.trading_mode ?? "paper"}
                  onChange={(event) => setSettings((current) => current ? { ...current, trading_mode: event.target.value } : current)}
                >
                  <option value="paper">Paper</option>
                  <option value="live">Live</option>
                </select>
              </label>
              <label className="flex items-center justify-between gap-3 rounded-2xl border border-slate-800/80 bg-slate-950/70 px-3 py-3">
                <span className="text-slate-300">Live enabled</span>
                <input
                  type="checkbox"
                  checked={settings?.live_trading_enabled ?? false}
                  onChange={(event) => setSettings((current) => current ? { ...current, live_trading_enabled: event.target.checked } : current)}
                />
              </label>
              <button
                className="w-full rounded-2xl bg-accent px-3 py-3 text-sm font-semibold text-slate-950 transition hover:bg-accent/90"
                onClick={() => void handleSettingsSave()}
              >
                {settingsSaving ? "Saving..." : "Save settings"}
              </button>
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
