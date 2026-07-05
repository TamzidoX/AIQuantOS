import { useEffect, useMemo, useState } from "react";
import { fetchHealth, fetchSystemInfo, type SystemInfo } from "./api/client";
import { Footer } from "./components/Footer";
import { Header } from "./components/Header";
import { DesktopShell } from "./components/DesktopShell";
import { ProfilePanel } from "./components/ProfilePanel";
import { AdminLoginPage } from "./pages/administration/AdminLoginPage";
import { AdministrationPanel } from "./pages/administration/AdministrationPanel";
import { ConfigurationPage } from "./pages/ConfigurationPage";

export default function App() {
  const [systemInfo, setSystemInfo] = useState<SystemInfo | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [activePage, setActivePage] = useState<"home" | "configuration" | "admin">("home");
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [authBusy, setAuthBusy] = useState(false);
  const [authMessage, setAuthMessage] = useState<string | null>(null);
  const [authForm, setAuthForm] = useState({ email: "", password: "", displayName: "" });
  const [resetMode, setResetMode] = useState(false);
  const [userGroups, setUserGroups] = useState<Array<{ id: number; name: string; is_admin: boolean; permissions: string[] }>>([]);
  const [isAdminUser, setIsAdminUser] = useState(false);
  const [showProfileView, setShowProfileView] = useState(false);
  const [displayName, setDisplayName] = useState("Trader");

  const refreshSystemData = async () => {
    setError(null);
    try {
      const [, infoData] = await Promise.all([fetchHealth(), fetchSystemInfo()]);
      setSystemInfo(infoData);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load system info.");
    }
  };

  useEffect(() => {
    const syncPage = () => {
      const pathname = window.location.pathname;
      if (pathname === "/admin" || pathname === "/admin/") {
        setActivePage("admin");
      } else if (pathname === "/configuration" || pathname === "/configuration/") {
        setActivePage("configuration");
      } else {
        setActivePage("home");
      }
    };

    syncPage();
    window.addEventListener("popstate", syncPage);
    return () => window.removeEventListener("popstate", syncPage);
  }, []);

  useEffect(() => {
    const savedToken = window.localStorage.getItem("ai_quant_token");
    if (savedToken) {
      setIsAuthenticated(true);
      void fetch("/api/v1/admin/me", { headers: { Authorization: `Bearer ${savedToken}` } })
        .then((response) => response.ok ? response.json() : null)
        .then((data) => {
          if (data) {
            setUserGroups(data.groups ?? []);
            setIsAdminUser(Boolean(data.is_admin));
          }
        })
        .catch(() => undefined);
      void fetch("/api/v1/accounts/me", { headers: { Authorization: `Bearer ${savedToken}` } })
        .then((response) => response.ok ? response.json() : null)
        .then((data) => {
          if (data?.display_name) {
            setDisplayName(data.display_name);
          } else if (data?.email) {
            setDisplayName(data.email.split("@")[0]);
          }
        })
        .catch(() => undefined);
    }
  }, []);

  useEffect(() => {
    void refreshSystemData();
  }, []);

  useEffect(() => {
    const handleSiteSettingsUpdated = () => {
      void refreshSystemData();
    };

    window.addEventListener("site-settings-updated", handleSiteSettingsUpdated);
    return () => window.removeEventListener("site-settings-updated", handleSiteSettingsUpdated);
  }, []);

  const appName = useMemo(() => systemInfo?.app_name ?? "AI Trading Platform", [systemInfo]);
  const loginPanelTitle = useMemo(() => systemInfo?.login_panel_title ?? "Secure trading workspace", [systemInfo]);
  const loginPanelSubtitle = useMemo(() => systemInfo?.login_panel_subtitle ?? "Manage your desk from one secure place.", [systemInfo]);
  const loginPanelBadge = useMemo(() => systemInfo?.login_panel_badge ?? "Live platform", [systemInfo]);

  const handleAuthSubmit = async (mode: "login" | "register") => {
    setAuthBusy(true);
    setAuthMessage(null);
    try {
      const endpoint = mode === "register" ? "/api/v1/auth/register" : "/api/v1/auth/login";
      const payload =
        mode === "register"
          ? {
              email: authForm.email,
              password: authForm.password,
              display_name: authForm.displayName || undefined,
            }
          : {
              email: authForm.email,
              password: authForm.password,
            };

      const response = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || (mode === "register" ? "Registration failed" : "Login failed"));
      }

      if (typeof window !== "undefined" && data.access_token) {
        window.localStorage.setItem("ai_quant_token", data.access_token);
      }
      setAuthForm((current) => ({ ...current, password: "" }));
      setIsAuthenticated(true);
      setAuthMessage(mode === "register" ? "Account created. You can now access the platform." : "Signed in successfully.");
      if (typeof window !== "undefined") {
        const token = data.access_token;
        if (token) {
          void fetch("/api/v1/admin/me", { headers: { Authorization: `Bearer ${token}` } })
            .then((response) => response.ok ? response.json() : null)
            .then((data) => {
              if (data) {
                setUserGroups(data.groups ?? []);
                setIsAdminUser(Boolean(data.is_admin));
              }
            })
            .catch(() => undefined);
          void fetch("/api/v1/accounts/me", { headers: { Authorization: `Bearer ${token}` } })
            .then((response) => response.ok ? response.json() : null)
            .then((data) => {
              if (data?.display_name) {
                setDisplayName(data.display_name);
              } else if (data?.email) {
                setDisplayName(data.email.split("@")[0]);
              }
            })
            .catch(() => undefined);
        }

        if (window.location.pathname === "/admin" || window.location.pathname === "/admin/") {
          window.history.replaceState({}, "", "/admin");
          setActivePage("admin");
        }
      }
    } catch (error) {
      setAuthMessage(error instanceof Error ? error.message : "Authentication failed.");
    } finally {
      setAuthBusy(false);
    }
  };

  const handleSocialAuth = async (provider: "google" | "facebook") => {
    setAuthBusy(true);
    setAuthMessage(null);
    try {
      const response = await fetch("/api/v1/auth/social", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          provider,
          email: authForm.email || `${provider}@example.com`,
          display_name: authForm.displayName || provider,
        }),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || `${provider} sign-in failed`);
      }
      if (typeof window !== "undefined" && data.access_token) {
        window.localStorage.setItem("ai_quant_token", data.access_token);
        void fetch("/api/v1/accounts/me", { headers: { Authorization: `Bearer ${data.access_token}` } })
          .then((response) => response.ok ? response.json() : null)
          .then((accountData) => {
            if (accountData?.display_name) {
              setDisplayName(accountData.display_name);
            } else if (accountData?.email) {
              setDisplayName(accountData.email.split("@")[0]);
            }
          })
          .catch(() => undefined);
      }
      setIsAuthenticated(true);
      setAuthMessage(`${provider} sign-in successful.`);
    } catch (error) {
      setAuthMessage(error instanceof Error ? error.message : "Social authentication failed.");
    } finally {
      setAuthBusy(false);
    }
  };

  const handlePasswordReset = async () => {
    setAuthBusy(true);
    setAuthMessage(null);
    try {
      const response = await fetch("/api/v1/auth/password-reset", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: authForm.email, new_password: authForm.password }),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || "Password reset failed");
      }
      setResetMode(false);
      setAuthMessage(data.message || "Password updated successfully.");
    } catch (error) {
      setAuthMessage(error instanceof Error ? error.message : "Password reset failed.");
    } finally {
      setAuthBusy(false);
    }
  };

  const hasAccessToAdmin = isAdminUser || userGroups.some((group) => group.is_admin || group.permissions.includes("admin:settings") || group.permissions.includes("*"));

  const routeToHome = () => {
    if (typeof window !== "undefined") {
      window.history.pushState({}, "", "/");
    }
    setActivePage("home");
  };

  const handleLogout = () => {
    if (typeof window !== "undefined") {
      window.localStorage.removeItem("ai_quant_token");
      window.history.pushState({}, "", "/");
    }
    setIsAuthenticated(false);
    setUserGroups([]);
    setIsAdminUser(false);
    setDisplayName("Trader");
    setActivePage("home");
    setShowProfileView(false);
    setAuthMessage("Signed out successfully.");
  };

  const handleOpenProfile = () => {
    setActivePage("home");
    setShowProfileView(true);
  };

  if (!isAuthenticated && activePage === "admin") {
    return (
      <AdminLoginPage
        appName={appName}
        authForm={authForm}
        authBusy={authBusy}
        authMessage={authMessage}
        onEmailChange={(value) => setAuthForm((current) => ({ ...current, email: value }))}
        onPasswordChange={(value) => setAuthForm((current) => ({ ...current, password: value }))}
        onSubmit={() => void handleAuthSubmit("login")}
        onBack={routeToHome}
      />
    );
  }

  if (!isAuthenticated) {
    return (
      <div className="flex min-h-screen flex-col bg-[radial-gradient(circle_at_top_left,_rgba(56,189,248,0.16),_transparent_30%),linear-gradient(135deg,_#020617_0%,_#111827_45%,_#020617_100%)] text-slate-100">
        <main className="flex flex-1 items-center justify-center px-3 py-4 sm:px-5 sm:py-6 lg:px-8 lg:py-8">
          <div className="grid w-full max-w-6xl overflow-hidden rounded-[1.75rem] border border-slate-800/80 bg-slate-900/80 shadow-[0_25px_120px_rgba(2,6,23,0.65)] backdrop-blur xl:grid-cols-[1.05fr_0.95fr]">
            <section className="relative flex flex-col justify-between overflow-hidden bg-slate-950/75 px-5 py-6 sm:px-7 sm:py-8 lg:px-10 lg:py-10">
              <div className="absolute inset-0 bg-[radial-gradient(circle_at_top_right,_rgba(34,211,238,0.18),_transparent_35%)]" />
              <div className="relative z-10">
                <div className="mb-6 flex items-center gap-3">
                  <div className="flex h-11 w-11 items-center justify-center rounded-2xl border border-sky-400/30 bg-sky-500/10">
                    <span className="text-lg font-semibold text-sky-300">AI</span>
                  </div>
                  <div>
                    <p className="text-sm font-semibold uppercase tracking-[0.28em] text-sky-300">AI Trading Suite</p>
                    <p className="text-sm text-slate-400">Secure trading workspace</p>
                  </div>
                </div>
                <div className="max-w-md rounded-[1.4rem] border border-sky-400/20 bg-slate-900/70 p-5 shadow-lg shadow-sky-950/40">
                  <p className="text-sm font-semibold uppercase tracking-[0.28em] text-sky-300">{loginPanelBadge}</p>
                  <h2 className="mt-3 text-2xl font-semibold leading-tight text-white sm:text-3xl lg:text-[2rem]">{loginPanelTitle}</h2>
                  <p className="mt-3 text-sm leading-6 text-slate-400 sm:text-[0.95rem]">
                    {loginPanelSubtitle}
                  </p>
                </div>
              </div>
              <div className="relative z-10 mt-6 flex flex-wrap gap-2 text-sm text-slate-400">
                <span className="rounded-full border border-slate-700 bg-slate-900/70 px-3 py-1">Realtime insights</span>
                <span className="rounded-full border border-slate-700 bg-slate-900/70 px-3 py-1">Secure access</span>
                <span className="rounded-full border border-slate-700 bg-slate-900/70 px-3 py-1">Responsive UI</span>
              </div>
            </section>

            <section className="px-4 py-5 sm:px-7 sm:py-7 lg:px-10 lg:py-10">
              <div className="mx-auto flex max-w-md flex-col">
                <div className="mb-5 flex flex-col items-start gap-2">
                  <div className="inline-flex items-center rounded-full border border-slate-700 bg-slate-950/80 px-3 py-1 text-[11px] font-semibold uppercase tracking-[0.3em] text-slate-300">
                    {authMode === "login" && !resetMode ? "Welcome back" : authMode === "register" ? "Create account" : "Reset access"}
                  </div>
                  <div>
                    <h3 className="text-2xl font-semibold text-white sm:text-[1.7rem]">{resetMode ? "Recover your password" : authMode === "register" ? "Join the platform" : "Sign in to access the platform"}</h3>
                    <p className="mt-2 text-sm leading-6 text-slate-400">
                      {resetMode
                        ? "Enter your email and we’ll guide you through a secure password reset."
                        : authMode === "register"
                          ? "Create a workspace account in seconds and start with a modern dashboard."
                          : "Register a new account or use the demo account to continue."}
                    </p>
                  </div>
                </div>

                {authMessage && (
                  <div className="mb-4 rounded-2xl border border-accent/30 bg-accent/10 px-4 py-3 text-sm text-accent">
                    {authMessage}
                  </div>
                )}

                <div className="mb-4 grid grid-cols-3 gap-2 rounded-2xl border border-slate-800 bg-slate-950/70 p-1.5">
                  {[
                    { key: "login", label: "Login" },
                    { key: "register", label: "Register" },
                    { key: "reset", label: "Reset" },
                  ].map((tab) => {
                    const isActive = tab.key === "reset" ? resetMode : authMode === tab.key;
                    return (
                      <button
                        key={tab.key}
                        type="button"
                        className={`rounded-xl px-3 py-2 text-sm font-medium transition ${isActive ? "bg-accent text-slate-950 shadow" : "bg-transparent text-slate-400 hover:bg-slate-800 hover:text-slate-200"}`}
                        onClick={() => {
                          if (tab.key === "reset") {
                            setResetMode(true);
                            setAuthMode("login");
                          } else {
                            setResetMode(false);
                            setAuthMode(tab.key as "login" | "register");
                          }
                        }}
                      >
                        {tab.label}
                      </button>
                    );
                  })}
                </div>

                <div className="space-y-3">
                  {authMode === "register" && (
                    <label className="grid gap-2 text-sm text-slate-300">
                      <span className="text-sm font-medium text-slate-300">Display Name</span>
                      <input
                        className="rounded-2xl border border-slate-700 bg-slate-950/80 px-4 py-3 text-white outline-none transition focus:border-sky-400 focus:ring-2 focus:ring-sky-400/20"
                        value={authForm.displayName}
                        onChange={(event) => setAuthForm((current) => ({ ...current, displayName: event.target.value }))}
                        placeholder="Optional"
                      />
                    </label>
                  )}
                  <label className="grid gap-2 text-sm text-slate-300">
                    <span className="text-sm font-medium text-slate-300">Email</span>
                    <input
                      type="email"
                      className="rounded-2xl border border-slate-700 bg-slate-950/80 px-4 py-3 text-white outline-none transition focus:border-sky-400 focus:ring-2 focus:ring-sky-400/20"
                      value={authForm.email}
                      onChange={(event) => setAuthForm((current) => ({ ...current, email: event.target.value }))}
                      placeholder="trader@example.com"
                    />
                  </label>
                  <label className="grid gap-2 text-sm text-slate-300">
                    <span className="text-sm font-medium text-slate-300">Password</span>
                    <input
                      type="password"
                      className="rounded-2xl border border-slate-700 bg-slate-950/80 px-4 py-3 text-white outline-none transition focus:border-sky-400 focus:ring-2 focus:ring-sky-400/20"
                      value={authForm.password}
                      onChange={(event) => setAuthForm((current) => ({ ...current, password: event.target.value }))}
                      placeholder="At least 8 characters"
                    />
                  </label>

                  <button
                    type="button"
                    className="w-full rounded-2xl bg-accent px-4 py-3 text-sm font-semibold text-slate-950 transition hover:bg-accent/90 disabled:cursor-not-allowed disabled:opacity-60"
                    onClick={() => void (resetMode ? handlePasswordReset() : handleAuthSubmit(authMode))}
                    disabled={authBusy}
                  >
                    {authBusy ? "Working..." : resetMode ? "Reset Password" : authMode === "register" ? "Create Account" : "Sign In"}
                  </button>

                  <div className="grid gap-2 sm:grid-cols-2">
                    <button type="button" className="w-full rounded-2xl border border-slate-700 bg-slate-900/80 px-3 py-2.5 text-sm text-white transition hover:bg-slate-800" onClick={() => void handleSocialAuth("google")} disabled={authBusy}>Continue with Google</button>
                    <button type="button" className="w-full rounded-2xl border border-slate-700 bg-slate-900/80 px-3 py-2.5 text-sm text-white transition hover:bg-slate-800" onClick={() => void handleSocialAuth("facebook")} disabled={authBusy}>Continue with Facebook</button>
                  </div>

                  <p className="text-center text-xs leading-5 text-slate-500">
                    Demo login is available with demo@trading.local / demo1234.
                  </p>
                </div>
              </div>
            </section>
          </div>
        </main>
        <Footer copyright={systemInfo?.copyright} developer={systemInfo?.developer} footerLinkUrl={systemInfo?.footer_link_url} />
      </div>
    );
  }

  if (activePage === "admin" && !hasAccessToAdmin) {
    return (
      <div className="flex min-h-screen flex-col">
        <Header appName={appName} activePage={activePage} isAuthenticated={isAuthenticated} displayName={displayName} showAdminLink={hasAccessToAdmin} onLogout={handleLogout} onOpenProfile={handleOpenProfile} />
        <main className="flex flex-1 flex-col p-6">
          <div className="rounded border border-accent/40 bg-accent/10 p-4 text-sm text-accent">
            Your current user group does not grant access to administration.
          </div>
        </main>
        <Footer copyright={systemInfo?.copyright} developer={systemInfo?.developer} footerLinkUrl={systemInfo?.footer_link_url} />
      </div>
    );
  }

  if (activePage === "admin") {
    return (
      <AdministrationPanel displayName={displayName} onLogout={handleLogout} />
    );
  }

  if (activePage === "configuration") {
    return (
      <ConfigurationPage
        appName={appName}
        isAuthenticated={isAuthenticated}
        displayName={displayName}
        showAdminLink={hasAccessToAdmin}
        onLogout={handleLogout}
        onOpenProfile={handleOpenProfile}
        footerCopyright={systemInfo?.copyright}
        footerDeveloper={systemInfo?.developer}
        footerLinkUrl={systemInfo?.footer_link_url}
      />
    );
  }

  return (
    <div className="flex min-h-screen flex-col">
      <Header appName={appName} activePage={activePage} isAuthenticated={isAuthenticated} displayName={displayName} showAdminLink={hasAccessToAdmin} onLogout={handleLogout} onOpenProfile={handleOpenProfile} />
      <main className="flex flex-1 flex-col">
        {error && (
          <p className="m-6 rounded border border-red-500/50 bg-red-500/10 p-4 text-red-300">
            {error}
          </p>
        )}
        {showProfileView ? (
          <div className="p-6">
            <ProfilePanel
              onClose={() => setShowProfileView(false)}
              onProfileUpdated={(profile) => {
                setDisplayName(profile.display_name || profile.email || displayName);
              }}
            />
          </div>
        ) : (
          <div className="p-6">
            <DesktopShell displayName={displayName} />
          </div>
        )}
      </main>
      <Footer copyright={systemInfo?.copyright} developer={systemInfo?.developer} footerLinkUrl={systemInfo?.footer_link_url} />
    </div>
  );
}
