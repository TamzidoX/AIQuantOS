import { useEffect, useMemo, useState } from "react";

interface AdminStatus {
  app_name: string;
  environment: string;
  trading_mode: string;
  live_trading_enabled: boolean;
  live_trading_available: boolean;
  mt5_enabled: boolean;
  redis_ready: boolean;
  db_ready: boolean;
}

interface AdminSettings {
  trading_mode: string;
  live_trading_enabled: boolean;
  live_trading_available: boolean;
  risk_limit: number;
  max_concurrent_trades: number;
  max_symbol_exposure: number;
  ai_provider: string;
  ai_api_key: string;
  ai_base_url: string;
  ai_model: string;
  ai_enabled: boolean;
}

interface AdminGroup {
  id: number;
  name: string;
  description: string | null;
  permissions: string[];
  is_admin: boolean;
  member_count: number;
}

const defaultSettings: AdminSettings = {
  trading_mode: "paper",
  live_trading_enabled: false,
  live_trading_available: false,
  risk_limit: 1000,
  max_concurrent_trades: 3,
  max_symbol_exposure: 0.2,
  ai_provider: "gemini",
  ai_api_key: "",
  ai_base_url: "",
  ai_model: "",
  ai_enabled: false,
};

export function AdminPage() {
  const [status, setStatus] = useState<AdminStatus | null>(null);
  const [settings, setSettings] = useState<AdminSettings>(defaultSettings);
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(true);
  const [isAuthorized, setIsAuthorized] = useState(false);
  const [groups, setGroups] = useState<AdminGroup[]>([]);
  const [groupForm, setGroupForm] = useState({ name: "", description: "", permissions: "", is_admin: false });
  const [groupMemberEmail, setGroupMemberEmail] = useState("");
  const [groupTargetId, setGroupTargetId] = useState<number | null>(null);
  const [promoteEmail, setPromoteEmail] = useState("");
  const [groupBusy, setGroupBusy] = useState(false);

  const loadAdminState = async () => {
    setLoading(true);
    setMessage("");
    try {
      const token = typeof window !== "undefined" ? window.localStorage.getItem("ai_quant_token") : null;
      const headers = token ? { Authorization: `Bearer ${token}` } : undefined;
      const statusResponse = await fetch("/api/v1/system/info", { headers });
      const settingsResponse = await fetch("/api/v1/trading/settings", { headers });
      const adminResponse = await fetch("/api/v1/admin/me", { headers });
      if (!statusResponse.ok || !settingsResponse.ok) {
        throw new Error("Unable to load admin state");
      }
      const statusData = await statusResponse.json();
      const settingsData = await settingsResponse.json();
      const adminData = adminResponse.ok ? await adminResponse.json().catch(() => ({})) : null;
      setStatus({
        app_name: statusData.app_name ?? "AI Trading Platform",
        environment: statusData.environment ?? "development",
        trading_mode: statusData.trading_mode ?? "paper",
        live_trading_enabled: Boolean(statusData.live_trading_enabled),
        live_trading_available: Boolean(statusData.live_trading_available),
        mt5_enabled: Boolean(statusData.mt5_enabled),
        redis_ready: true,
        db_ready: true,
      });
      setSettings({
        trading_mode: settingsData.trading_mode ?? "paper",
        live_trading_enabled: Boolean(settingsData.live_trading_enabled),
        live_trading_available: Boolean(settingsData.live_trading_available),
        risk_limit: Number(settingsData.risk_limit ?? 1000),
        max_concurrent_trades: Number(settingsData.max_concurrent_trades ?? 3),
        max_symbol_exposure: Number(settingsData.max_symbol_exposure ?? 0.2),
        ai_provider: settingsData.ai_provider ?? "gemini",
        ai_api_key: settingsData.ai_api_key ?? "",
        ai_base_url: settingsData.ai_base_url ?? "",
        ai_model: settingsData.ai_model ?? "",
        ai_enabled: Boolean(settingsData.ai_enabled),
      });
      const groupsResponse = await fetch("/api/v1/admin/groups", { headers });
      if (!adminResponse.ok || !adminData?.is_admin) {
        throw new Error("You do not have access to administration.");
      }
      if (groupsResponse.ok) {
        const groupsPayload = await groupsResponse.json();
        setGroups(groupsPayload.groups ?? []);
      }
      setIsAuthorized(true);
    } catch (error) {
      setIsAuthorized(false);
      setMessage(error instanceof Error ? error.message : "Unable to load admin state");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const token = typeof window !== "undefined" ? window.localStorage.getItem("ai_quant_token") : null;
    if (!token) {
      setIsAuthorized(false);
      setLoading(false);
      return;
    }

    void loadAdminState();
  }, []);

  const summaryCards = useMemo(
    () => [
      { label: "Application", value: status?.app_name ?? "—" },
      { label: "Environment", value: status?.environment ?? "—" },
      { label: "Trading Mode", value: status?.trading_mode ?? "—" },
      { label: "Live Trading", value: status?.live_trading_enabled ? "Enabled" : "Disabled" },
      { label: "MT5", value: status?.mt5_enabled ? "Connected" : "Idle" },
      { label: "Redis", value: status?.redis_ready ? "Healthy" : "Offline" },
      { label: "Database", value: status?.db_ready ? "Healthy" : "Offline" },
    ],
    [status],
  );

  const handleSave = async () => {
    setMessage("");
    try {
      const token = typeof window !== "undefined" ? window.localStorage.getItem("ai_quant_token") : null;
      const response = await fetch("/api/v1/trading/settings", {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify(settings),
      });
      if (!response.ok) {
        throw new Error(`Save failed: ${response.status}`);
      }
      setMessage("Platform settings saved.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Unable to save settings.");
    }
  };

  const handleCreateGroup = async () => {
    setGroupBusy(true);
    setMessage("");
    try {
      const token = typeof window !== "undefined" ? window.localStorage.getItem("ai_quant_token") : null;
      const response = await fetch("/api/v1/admin/groups", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify({
          name: groupForm.name,
          description: groupForm.description || undefined,
          permissions: groupForm.permissions.split(",").map((item) => item.trim()).filter(Boolean),
          is_admin: groupForm.is_admin,
        }),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || "Unable to create group");
      }
      setGroups((current) => [...current, data]);
      setGroupForm({ name: "", description: "", permissions: "", is_admin: false });
      setMessage(`Group ${data.name} created.`);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Unable to create group.");
    } finally {
      setGroupBusy(false);
    }
  };

  const handleAssignUserToGroup = async () => {
    if (!groupTargetId) {
      setMessage("Please select a group first.");
      return;
    }
    setGroupBusy(true);
    setMessage("");
    try {
      const token = typeof window !== "undefined" ? window.localStorage.getItem("ai_quant_token") : null;
      const response = await fetch(`/api/v1/admin/groups/${groupTargetId}/users`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify({ email: groupMemberEmail }),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || "Unable to assign user");
      }
      setGroups((current) => current.map((group) => group.id === groupTargetId ? data : group));
      setGroupMemberEmail("");
      setGroupTargetId(null);
      setMessage(`User added to ${data.name}.`);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Unable to assign user.");
    } finally {
      setGroupBusy(false);
    }
  };

  const handlePromoteUser = async () => {
    setGroupBusy(true);
    setMessage("");
    try {
      const token = typeof window !== "undefined" ? window.localStorage.getItem("ai_quant_token") : null;
      const response = await fetch("/api/v1/admin/users/promote", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify({ email: promoteEmail }),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || "Unable to promote user");
      }
      setPromoteEmail("");
      setMessage(`User promoted to ${data.name}.`);
      await loadAdminState();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Unable to promote user.");
    } finally {
      setGroupBusy(false);
    }
  };

  return (
    <div className="mx-auto flex w-full max-w-6xl flex-col gap-6 p-6">
      <div className="rounded-lg border border-surface-border bg-surface-elevated p-6">
        <h2 className="text-2xl font-semibold text-white">Administration</h2>
        <p className="mt-2 text-sm text-gray-400">
          Control runtime behavior, trading safeguards, and platform readiness from one place.
        </p>
      </div>
      {message && (
        <div className="rounded border border-accent/40 bg-accent/10 p-3 text-sm text-accent">{message}</div>
      )}
      {!isAuthorized ? (
        <section className="rounded-lg border border-surface-border bg-surface-elevated p-6">
          <h3 className="text-lg font-semibold text-white">Access restricted</h3>
          <p className="mt-2 text-sm text-gray-400">
            Your current session does not have access to administration. Please sign in with an admin-enabled account.
          </p>
        </section>
      ) : loading ? (
        <div className="rounded border border-surface-border bg-surface-elevated p-6 text-sm text-gray-400">
          Loading admin state...
        </div>
      ) : (
        <div className="grid gap-6 lg:grid-cols-[1.1fr_0.9fr]">
          <section className="rounded-lg border border-surface-border bg-surface-elevated p-6">
            <h3 className="text-lg font-semibold text-white">Platform Overview</h3>
            <div className="mt-4 grid gap-3 md:grid-cols-2">
              {summaryCards.map((card) => (
                <div key={card.label} className="rounded border border-surface-border bg-surface p-4">
                  <p className="text-xs uppercase tracking-[0.25em] text-gray-500">{card.label}</p>
                  <p className="mt-2 text-sm font-medium text-white">{card.value}</p>
                </div>
              ))}
            </div>
          </section>
          <section className="rounded-lg border border-surface-border bg-surface-elevated p-6">
            <h3 className="text-lg font-semibold text-white">User Group Management</h3>
            <div className="mt-4 space-y-4">
              <div className="rounded border border-surface-border bg-surface/70 p-4">
                <h4 className="text-sm font-semibold text-white">Create a User Group</h4>
                <div className="mt-3 space-y-3">
                  <label className="grid gap-2 text-sm text-gray-300">
                    Group Name
                    <input
                      className="rounded border border-surface-border bg-surface p-2 text-white"
                      value={groupForm.name}
                      onChange={(event) => setGroupForm((current) => ({ ...current, name: event.target.value }))}
                      placeholder="research"
                    />
                  </label>
                  <label className="grid gap-2 text-sm text-gray-300">
                    Description
                    <input
                      className="rounded border border-surface-border bg-surface p-2 text-white"
                      value={groupForm.description}
                      onChange={(event) => setGroupForm((current) => ({ ...current, description: event.target.value }))}
                      placeholder="Team or department"
                    />
                  </label>
                  <label className="grid gap-2 text-sm text-gray-300">
                    Permissions (comma separated)
                    <input
                      className="rounded border border-surface-border bg-surface p-2 text-white"
                      value={groupForm.permissions}
                      onChange={(event) => setGroupForm((current) => ({ ...current, permissions: event.target.value }))}
                      placeholder="trading:read,admin:settings"
                    />
                  </label>
                  <label className="flex items-center gap-3 text-sm text-gray-300">
                    <input
                      type="checkbox"
                      checked={groupForm.is_admin}
                      onChange={(event) => setGroupForm((current) => ({ ...current, is_admin: event.target.checked }))}
                    />
                    Grant full admin control
                  </label>
                  <button
                    type="button"
                    className="w-full rounded bg-accent px-4 py-2 font-medium text-white transition hover:bg-accent/90"
                    onClick={() => void handleCreateGroup()}
                    disabled={groupBusy}
                  >
                    {groupBusy ? "Working..." : "Create Group"}
                  </button>
                </div>
              </div>
              <div className="rounded border border-surface-border bg-surface/70 p-4">
                <h4 className="text-sm font-semibold text-white">Assign User to Group</h4>
                <div className="mt-3 space-y-3">
                  <label className="grid gap-2 text-sm text-gray-300">
                    Select Group
                    <select
                      className="rounded border border-surface-border bg-surface p-2 text-white"
                      value={groupTargetId ?? ""}
                      onChange={(event) => setGroupTargetId(event.target.value ? Number(event.target.value) : null)}
                    >
                      <option value="">Choose a group</option>
                      {groups.map((group) => (
                        <option key={group.id} value={group.id}>
                          {group.name} ({group.member_count} members)
                        </option>
                      ))}
                    </select>
                  </label>
                  <label className="grid gap-2 text-sm text-gray-300">
                    User Email
                    <input
                      className="rounded border border-surface-border bg-surface p-2 text-white"
                      value={groupMemberEmail}
                      onChange={(event) => setGroupMemberEmail(event.target.value)}
                      placeholder="user@example.com"
                    />
                  </label>
                  <button
                    type="button"
                    className="w-full rounded bg-accent px-4 py-2 font-medium text-white transition hover:bg-accent/90"
                    onClick={() => void handleAssignUserToGroup()}
                    disabled={groupBusy}
                  >
                    {groupBusy ? "Working..." : "Assign User"}
                  </button>
                </div>
              </div>
              <div className="rounded border border-surface-border bg-surface/70 p-4">
                <h4 className="text-sm font-semibold text-white">Promote User to Admin Group</h4>
                <div className="mt-3 space-y-3">
                  <label className="grid gap-2 text-sm text-gray-300">
                    User Email
                    <input
                      className="rounded border border-surface-border bg-surface p-2 text-white"
                      value={promoteEmail}
                      onChange={(event) => setPromoteEmail(event.target.value)}
                      placeholder="user@example.com"
                    />
                  </label>
                  <button
                    type="button"
                    className="w-full rounded bg-accent px-4 py-2 font-medium text-white transition hover:bg-accent/90"
                    onClick={() => void handlePromoteUser()}
                    disabled={groupBusy}
                  >
                    {groupBusy ? "Working..." : "Promote User"}
                  </button>
                </div>
              </div>
              <div className="rounded border border-surface-border bg-surface/70 p-4">
                <h4 className="text-sm font-semibold text-white">Existing Groups</h4>
                <div className="mt-3 space-y-2">
                  {groups.length === 0 ? (
                    <p className="text-sm text-gray-400">No groups defined yet.</p>
                  ) : (
                    groups.map((group) => (
                      <div key={group.id} className="rounded border border-surface-border bg-surface p-3">
                        <div className="flex items-center justify-between gap-3">
                          <div>
                            <p className="text-sm font-medium text-white">{group.name}</p>
                            <p className="text-xs text-gray-400">{group.description || "No description"}</p>
                          </div>
                          <span className="rounded bg-accent/20 px-2 py-1 text-xs text-accent">
                            {group.is_admin ? "Admin Group" : "Standard Group"}
                          </span>
                        </div>
                        <p className="mt-2 text-xs text-gray-400">
                          Permissions: {group.permissions.length > 0 ? group.permissions.join(", ") : "None"}
                        </p>
                        <p className="mt-1 text-xs text-gray-500">Members: {group.member_count}</p>
                      </div>
                    ))
                  )}
                </div>
              </div>
            </div>
          </section>

          <section className="rounded-lg border border-surface-border bg-surface-elevated p-6">
            <h3 className="text-lg font-semibold text-white">Runtime Controls</h3>
            <div className="mt-4 space-y-4">
              <label className="grid gap-2 text-sm text-gray-300">
                Trading Mode
                <select
                  className="rounded border border-surface-border bg-surface p-2 text-white"
                  value={settings.trading_mode}
                  onChange={(event) => setSettings((current) => ({ ...current, trading_mode: event.target.value }))}
                >
                  <option value="paper">Paper</option>
                  <option value="live" disabled={!settings.live_trading_available}>Live</option>
                </select>
              </label>
              <label className="flex items-center gap-3 text-sm text-gray-300">
                <input
                  type="checkbox"
                  checked={settings.live_trading_enabled}
                  onChange={(event) =>
                    setSettings((current) => ({ ...current, live_trading_enabled: event.target.checked }))
                  }
                />
                Enable live trading
              </label>
              <p className="text-xs text-gray-500">
                {settings.live_trading_available
                  ? "Live trading is ready for MT5 authentication once the gateway or terminal runtime is configured."
                  : "Live trading is currently unavailable because the backend is missing MT5_GATEWAY_URL or a server-side MT5 terminal runtime."}
              </p>
              <label className="grid gap-2 text-sm text-gray-300">
                Daily Risk Limit
                <input
                  type="number"
                  className="rounded border border-surface-border bg-surface p-2 text-white"
                  value={settings.risk_limit}
                  onChange={(event) =>
                    setSettings((current) => ({ ...current, risk_limit: Number(event.target.value) }))
                  }
                />
              </label>
              <label className="grid gap-2 text-sm text-gray-300">
                Max Concurrent Trades
                <input
                  type="number"
                  className="rounded border border-surface-border bg-surface p-2 text-white"
                  value={settings.max_concurrent_trades}
                  onChange={(event) =>
                    setSettings((current) => ({ ...current, max_concurrent_trades: Number(event.target.value) }))
                  }
                />
              </label>
              <label className="grid gap-2 text-sm text-gray-300">
                Max Symbol Exposure
                <input
                  type="number"
                  step="0.01"
                  className="rounded border border-surface-border bg-surface p-2 text-white"
                  value={settings.max_symbol_exposure}
                  onChange={(event) =>
                    setSettings((current) => ({ ...current, max_symbol_exposure: Number(event.target.value) }))
                  }
                />
              </label>
              <div className="rounded border border-surface-border bg-surface/70 p-4">
                <h4 className="text-sm font-semibold text-white">AI API Configuration</h4>
                <div className="mt-3 space-y-3">
                  <label className="flex items-center gap-3 text-sm text-gray-300">
                    <input
                      type="checkbox"
                      checked={settings.ai_enabled}
                      onChange={(event) =>
                        setSettings((current) => ({ ...current, ai_enabled: event.target.checked }))
                      }
                    />
                    Enable AI API
                  </label>
                  <label className="grid gap-2 text-sm text-gray-300">
                    Provider
                    <select
                      className="rounded border border-surface-border bg-surface p-2 text-white"
                      value={settings.ai_provider}
                      onChange={(event) =>
                        setSettings((current) => ({ ...current, ai_provider: event.target.value }))
                      }
                    >
                      <option value="gemini">Gemini</option>
                      <option value="openai">OpenAI</option>
                      <option value="anthropic">Anthropic</option>
                      <option value="custom">Custom</option>
                    </select>
                  </label>
                  <label className="grid gap-2 text-sm text-gray-300">
                    API Key
                    <input
                      type="password"
                      className="rounded border border-surface-border bg-surface p-2 text-white"
                      value={settings.ai_api_key}
                      onChange={(event) =>
                        setSettings((current) => ({ ...current, ai_api_key: event.target.value }))
                      }
                      placeholder="sk-..."
                    />
                  </label>
                  <label className="grid gap-2 text-sm text-gray-300">
                    Custom API Base URL
                    <input
                      type="url"
                      className="rounded border border-surface-border bg-surface p-2 text-white"
                      value={settings.ai_base_url}
                      onChange={(event) =>
                        setSettings((current) => ({ ...current, ai_base_url: event.target.value }))
                      }
                      placeholder="https://api.example.com/v1"
                    />
                  </label>
                  <label className="grid gap-2 text-sm text-gray-300">
                    Model
                    <input
                      className="rounded border border-surface-border bg-surface p-2 text-white"
                      value={settings.ai_model}
                      onChange={(event) =>
                        setSettings((current) => ({ ...current, ai_model: event.target.value }))
                      }
                      placeholder="gpt-4o-mini"
                    />
                  </label>
                </div>
              </div>
              <button
                type="button"
                className="w-full rounded bg-accent px-4 py-2 font-medium text-white transition hover:bg-accent/90"
                onClick={handleSave}
              >
                Save Controls
              </button>
            </div>
          </section>
        </div>
      )}
    </div>
  );
}
