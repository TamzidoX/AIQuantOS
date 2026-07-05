import { useEffect, useState } from "react";

interface SiteSettings {
  site_title: string;
  site_logo_url: string;
  footer_text: string;
  footer_link_url: string;
  login_panel_title: string;
  login_panel_subtitle: string;
  login_panel_badge: string;
}

const defaultSettings: SiteSettings = {
  site_title: "AI Trading Platform",
  site_logo_url: "",
  footer_text: "© A Project by Tamzid Hossain Patowary",
  footer_link_url: "",
  login_panel_title: "Secure trading workspace",
  login_panel_subtitle: "Manage your desk from one secure place.",
  login_panel_badge: "Live platform",
};

function getAuthHeaders(): HeadersInit {
  const token = window.localStorage.getItem("ai_quant_token");
  return {
    "Content-Type": "application/json",
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
  };
}

export function SiteSetupPage() {
  const [settings, setSettings] = useState<SiteSettings>(defaultSettings);
  const [message, setMessage] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    const loadSettings = async () => {
      setLoading(true);
      try {
        const response = await fetch("/api/v1/admin/site-settings", {
          headers: getAuthHeaders(),
        });
        if (!response.ok) {
          throw new Error("Unable to load site settings.");
        }
        const data = await response.json();
        setSettings({
          site_title: data.site_title ?? defaultSettings.site_title,
          site_logo_url: data.site_logo_url ?? defaultSettings.site_logo_url,
          footer_text: data.footer_text ?? defaultSettings.footer_text,
          footer_link_url: data.footer_link_url ?? defaultSettings.footer_link_url,
          login_panel_title: data.login_panel_title ?? defaultSettings.login_panel_title,
          login_panel_subtitle: data.login_panel_subtitle ?? defaultSettings.login_panel_subtitle,
          login_panel_badge: data.login_panel_badge ?? defaultSettings.login_panel_badge,
        });
      } catch (error) {
        setSettings(defaultSettings);
      } finally {
        setLoading(false);
      }
    };

    void loadSettings();
  }, []);

  if (loading) {
    return (
      <div className="rounded-3xl border border-slate-700/70 bg-slate-900/80 p-6 shadow-2xl">
        <div className="text-center text-sm text-slate-400">Loading site settings...</div>
      </div>
    );
  }

  const handleSave = async () => {
    setSaving(true);
    setMessage("");
    try {
      const response = await fetch("/api/v1/admin/site-settings", {
        method: "PUT",
        headers: getAuthHeaders(),
        body: JSON.stringify(settings),
      });
      if (!response.ok) {
        throw new Error("Unable to save site settings.");
      }
      window.dispatchEvent(new CustomEvent("site-settings-updated"));
      setMessage("Site settings saved successfully.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Unable to save site settings.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="rounded-3xl border border-slate-700/70 bg-slate-900/80 p-6 shadow-2xl">
      <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-2xl font-semibold text-white">Site Setup</h2>
          <p className="mt-2 text-sm text-slate-400">Update site title and logo displayed across the platform.</p>
        </div>
        <button
          type="button"
          disabled={saving}
          onClick={handleSave}
          className="rounded-2xl bg-accent px-4 py-2 text-sm font-semibold text-slate-950 transition hover:bg-accent/90 disabled:opacity-60"
        >
          {saving ? "Saving..." : "Save changes"}
        </button>
      </div>

      {message && (
        <div className="mb-4 rounded-2xl border border-accent/40 bg-accent/10 p-3 text-sm text-accent">
          {message}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <label className="grid gap-2 text-sm text-slate-300">
          Site Title
          <input
            type="text"
            value={settings.site_title}
            onChange={(event) => setSettings((current) => ({ ...current, site_title: event.target.value }))}
            className="rounded-2xl border border-slate-700 bg-slate-950 px-4 py-3 text-white outline-none focus:border-accent focus:ring-2 focus:ring-accent/20"
            placeholder="AI Trading Platform"
          />
        </label>
        <label className="grid gap-2 text-sm text-slate-300">
          Logo URL
          <input
            type="url"
            value={settings.site_logo_url}
            onChange={(event) => setSettings((current) => ({ ...current, site_logo_url: event.target.value }))}
            className="rounded-2xl border border-slate-700 bg-slate-950 px-4 py-3 text-white outline-none focus:border-accent focus:ring-2 focus:ring-accent/20"
            placeholder="https://example.com/logo.png"
          />
        </label>
        <label className="grid gap-2 text-sm text-slate-300">
          Footer Copyright Text
          <input
            type="text"
            value={settings.footer_text}
            onChange={(event) => setSettings((current) => ({ ...current, footer_text: event.target.value }))}
            className="rounded-2xl border border-slate-700 bg-slate-950 px-4 py-3 text-white outline-none focus:border-accent focus:ring-2 focus:ring-accent/20"
            placeholder="© 2026 AI Trading Platform"
          />
        </label>
        <label className="grid gap-2 text-sm text-slate-300">
          Footer Link URL
          <input
            type="url"
            value={settings.footer_link_url}
            onChange={(event) => setSettings((current) => ({ ...current, footer_link_url: event.target.value }))}
            className="rounded-2xl border border-slate-700 bg-slate-950 px-4 py-3 text-white outline-none focus:border-accent focus:ring-2 focus:ring-accent/20"
            placeholder="https://trading.local"
          />
        </label>
        <label className="grid gap-2 text-sm text-slate-300">
          Login Panel Title
          <input
            type="text"
            value={settings.login_panel_title}
            onChange={(event) => setSettings((current) => ({ ...current, login_panel_title: event.target.value }))}
            className="rounded-2xl border border-slate-700 bg-slate-950 px-4 py-3 text-white outline-none focus:border-accent focus:ring-2 focus:ring-accent/20"
            placeholder="Secure trading workspace"
          />
        </label>
        <label className="grid gap-2 text-sm text-slate-300">
          Login Panel Badge
          <input
            type="text"
            value={settings.login_panel_badge}
            onChange={(event) => setSettings((current) => ({ ...current, login_panel_badge: event.target.value }))}
            className="rounded-2xl border border-slate-700 bg-slate-950 px-4 py-3 text-white outline-none focus:border-accent focus:ring-2 focus:ring-accent/20"
            placeholder="Live platform"
          />
        </label>
        <label className="grid gap-2 text-sm text-slate-300 lg:col-span-2">
          Login Panel Subtitle
          <textarea
            value={settings.login_panel_subtitle}
            onChange={(event) => setSettings((current) => ({ ...current, login_panel_subtitle: event.target.value }))}
            className="min-h-24 rounded-2xl border border-slate-700 bg-slate-950 px-4 py-3 text-white outline-none focus:border-accent focus:ring-2 focus:ring-accent/20"
            placeholder="Manage your desk from one secure place."
          />
        </label>
      </div>

      <div className="mt-6 rounded-3xl border border-slate-700/50 bg-slate-950/80 p-4">
        <p className="text-sm text-slate-400">Preview</p>
        <div className="mt-4 flex flex-col gap-4 sm:flex-row sm:items-center">
          <div className="flex h-16 w-16 items-center justify-center rounded-3xl bg-[#3178c6] text-2xl font-bold text-white shadow-lg">
            TS
          </div>
          <div>
            <p className="text-lg font-semibold text-white">{settings.site_title}</p>
            <p className="text-sm text-slate-400">{settings.site_logo_url || "No logo URL set"}</p>
            <p className="mt-3 text-sm text-slate-200">{settings.footer_text}</p>
            <p className="mt-2 inline-flex w-fit rounded-full border border-accent/30 bg-accent/10 px-3 py-1 text-xs font-semibold uppercase tracking-[0.3em] text-accent">{settings.login_panel_badge}</p>
            <p className="mt-2 text-sm font-medium text-white">{settings.login_panel_title}</p>
            <p className="text-sm text-slate-400">{settings.login_panel_subtitle}</p>
            {settings.footer_link_url && (
              <a href={settings.footer_link_url} target="_blank" rel="noreferrer" className="text-accent hover:underline text-sm">
                {settings.footer_link_url}
              </a>
            )}
          </div>
        </div>
      </div>

      {settings.site_logo_url && (
        <div className="mt-6">
          <p className="mb-2 text-sm text-slate-400">Logo Preview</p>
          <div className="rounded-3xl border border-slate-700/50 bg-slate-950/80 p-4">
            <img src={settings.site_logo_url} alt="Site logo preview" className="max-h-32 w-auto rounded-xl object-contain" />
          </div>
        </div>
      )}
    </div>
  );
}
