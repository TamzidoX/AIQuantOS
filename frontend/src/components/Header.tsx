import { useState } from "react";
import { BrandLogo } from "./BrandLogo";

interface HeaderProps {
  appName: string;
  activePage?: "home" | "configuration" | "admin";
  isAuthenticated?: boolean;
  displayName?: string;
  showAdminLink?: boolean;
  onLogout?: () => void;
  onOpenProfile?: () => void;
}

const navigation = [
  { key: "home", label: "Dashboard", href: "/" },
  { key: "configuration", label: "Setting", href: "/configuration" },
  { key: "admin", label: "Admin", href: "/admin" },
] as const;

export function Header({ appName, activePage = "home", isAuthenticated = false, displayName = "User", showAdminLink = false, onLogout, onOpenProfile }: HeaderProps) {
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <header className="border-b border-surface-border bg-surface-elevated px-6 py-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="inline-flex items-center gap-3">
          <BrandLogo appName={appName} subtitle="Live trading suite" compact className="" />
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {navigation
            .filter((item) => item.key !== "admin" || (isAuthenticated && showAdminLink))
            .map((item) => {
              const isActive = activePage === item.key;
              return (
                <a
                  key={item.key}
                  href={item.href}
                  className={`rounded px-3 py-2 text-sm transition ${
                    isActive ? "bg-accent text-white" : "bg-surface text-gray-300 hover:bg-surface/80"
                  }`}
                >
                  {item.label}
                </a>
              );
            })}
          {isAuthenticated ? (
            <div className="relative">
              <button
                type="button"
                className="inline-flex items-center gap-2 rounded-full bg-slate-950 px-3 py-2 text-sm text-white shadow-sm ring-1 ring-slate-700 transition hover:bg-slate-900"
                onClick={() => setMenuOpen((current) => !current)}
                aria-label="Open user panel"
              >
                <span className="flex h-8 w-8 items-center justify-center rounded-full bg-emerald-500 text-xs font-semibold text-slate-950">
                  {displayName.charAt(0).toUpperCase()}
                </span>
                <span className="hidden sm:inline">{displayName}</span>
                <span className="text-slate-400">{menuOpen ? "▴" : "▾"}</span>
              </button>
              {menuOpen && (
                <div className="absolute right-0 z-10 mt-2 w-56 rounded-3xl border border-surface-border bg-surface p-3 shadow-2xl">
                  <div className="mb-3 rounded-2xl bg-slate-950/80 px-3 py-2 text-sm font-semibold text-white">
                    User Panel
                  </div>
                  <button
                    type="button"
                    className="flex w-full items-center justify-between rounded-2xl px-3 py-2 text-left text-sm text-gray-300 transition hover:bg-surface/80"
                    onClick={() => {
                      setMenuOpen(false);
                      onOpenProfile?.();
                    }}
                  >
                    <span>Profile</span>
                    <span className="text-xs text-slate-500">Edit</span>
                  </button>
                  <button
                    type="button"
                    className="flex w-full items-center justify-between rounded-2xl px-3 py-2 text-left text-sm text-gray-300 transition hover:bg-surface/80"
                    onClick={() => {
                      setMenuOpen(false);
                      window.location.hash = "#";
                    }}
                  >
                    <span>Workspace</span>
                    <span className="text-xs text-slate-500">Home</span>
                  </button>
                  <button
                    type="button"
                    className="flex w-full items-center justify-between rounded-2xl px-3 py-2 text-left text-sm text-gray-300 transition hover:bg-surface/80"
                    onClick={() => {
                      setMenuOpen(false);
                      onLogout?.();
                    }}
                  >
                    <span>Log out</span>
                    <span className="text-xs text-slate-500">Exit</span>
                  </button>
                </div>
              )}
            </div>
          ) : (
            <span className="rounded-full bg-accent/20 px-3 py-1 text-xs font-medium text-accent">
              Phase 1
            </span>
          )}
        </div>
      </div>
    </header>
  );
}
