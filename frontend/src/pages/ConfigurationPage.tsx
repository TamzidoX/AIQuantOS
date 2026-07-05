import { useState } from "react";
import { Footer } from "../components/Footer";
import { Header } from "../components/Header";

interface ConfigurationPageProps {
  appName: string;
  isAuthenticated: boolean;
  displayName: string;
  showAdminLink: boolean;
  onLogout: () => void;
  onOpenProfile: () => void;
  footerCopyright?: string;
  footerDeveloper?: string;
  footerLinkUrl?: string;
}

const sections = [
  {
    key: "general",
    label: "General",
    description: "Core workspace preferences and naming",
  },
  {
    key: "security",
    label: "Security",
    description: "Access rules and session protections",
  },
  {
    key: "integrations",
    label: "Integrations",
    description: "Connected services and automation hooks",
  },
] as const;

export function ConfigurationPage({
  appName,
  isAuthenticated,
  displayName,
  showAdminLink,
  onLogout,
  onOpenProfile,
  footerCopyright,
  footerDeveloper,
  footerLinkUrl,
}: ConfigurationPageProps) {
  const [activeSection, setActiveSection] = useState<(typeof sections)[number]["key"]>("general");

  return (
    <div className="flex min-h-screen flex-col bg-[radial-gradient(circle_at_top_left,_rgba(34,211,238,0.1),_transparent_30%),linear-gradient(135deg,_#020617_0%,_#0f172a_100%)] text-slate-100">
      <Header
        appName={appName}
        activePage="configuration"
        isAuthenticated={isAuthenticated}
        displayName={displayName}
        showAdminLink={showAdminLink}
        onLogout={onLogout}
        onOpenProfile={onOpenProfile}
      />

      <main className="flex-1 px-4 py-4 sm:px-6 sm:py-6">
        <div className="mx-auto max-w-6xl rounded-[1.6rem] border border-slate-800/80 bg-slate-900/80 p-4 shadow-[0_20px_90px_rgba(2,6,23,0.35)] sm:p-6">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.3em] text-sky-300">Configuration</p>
              <h2 className="mt-2 text-2xl font-semibold text-white sm:text-3xl">Control center</h2>
              <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-400">
                Adjust the parts of your workspace that shape the experience without leaving the main flow.
              </p>
            </div>
            <div className="rounded-full border border-slate-700 bg-slate-950/80 px-3 py-1 text-sm text-slate-300">
              {displayName}
            </div>
          </div>

          <nav className="mt-6 flex flex-wrap gap-2 rounded-[1.2rem] border border-slate-800/80 bg-slate-950/70 p-2">
            {sections.map((section) => {
              const isActive = section.key === activeSection;
              return (
                <button
                  key={section.key}
                  type="button"
                  onClick={() => setActiveSection(section.key)}
                  className={`rounded-2xl px-3 py-2 text-sm font-medium transition ${
                    isActive ? "bg-accent text-slate-950" : "bg-transparent text-slate-300 hover:bg-slate-800"
                  }`}
                >
                  {section.label}
                </button>
              );
            })}
          </nav>

          <div className="mt-6 grid gap-4 lg:grid-cols-[1.05fr_0.95fr]">
            <section className="rounded-[1.3rem] border border-slate-800/80 bg-slate-950/70 p-4 sm:p-5">
              <p className="text-sm font-semibold uppercase tracking-[0.25em] text-slate-400">{sections.find((item) => item.key === activeSection)?.label}</p>
              <h3 className="mt-2 text-xl font-semibold text-white">{sections.find((item) => item.key === activeSection)?.description}</h3>
              <div className="mt-4 space-y-3">
                <label className="flex items-center justify-between rounded-2xl border border-slate-800/80 bg-slate-900/70 px-3 py-3 text-sm text-slate-300">
                  <span>Workspace name</span>
                  <input className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-white outline-none" defaultValue={appName} />
                </label>
                <label className="flex items-center justify-between rounded-2xl border border-slate-800/80 bg-slate-900/70 px-3 py-3 text-sm text-slate-300">
                  <span>Show compact mode</span>
                  <input type="checkbox" defaultChecked className="h-4 w-4 rounded border-slate-700 bg-slate-950" />
                </label>
                <label className="flex items-center justify-between rounded-2xl border border-slate-800/80 bg-slate-900/70 px-3 py-3 text-sm text-slate-300">
                  <span>Auto-save preferences</span>
                  <input type="checkbox" defaultChecked className="h-4 w-4 rounded border-slate-700 bg-slate-950" />
                </label>
              </div>
            </section>

            <section className="rounded-[1.3rem] border border-slate-800/80 bg-slate-950/70 p-4 sm:p-5">
              <p className="text-sm font-semibold uppercase tracking-[0.25em] text-slate-400">Quick actions</p>
              <div className="mt-4 space-y-3">
                <div className="rounded-2xl border border-slate-800/80 bg-slate-900/70 p-4">
                  <p className="text-sm font-medium text-white">Preferences</p>
                  <p className="mt-1 text-sm text-slate-400">Keep the dashboard lightweight and focused on the tools you use daily.</p>
                </div>
                <div className="rounded-2xl border border-slate-800/80 bg-slate-900/70 p-4">
                  <p className="text-sm font-medium text-white">Security</p>
                  <p className="mt-1 text-sm text-slate-400">Review sessions, MFA hints, and access reviews from one place.</p>
                </div>
                <div className="rounded-2xl border border-slate-800/80 bg-slate-900/70 p-4">
                  <p className="text-sm font-medium text-white">Integrations</p>
                  <p className="mt-1 text-sm text-slate-400">Stay connected to your trading services and automation layers.</p>
                </div>
              </div>
            </section>
          </div>
        </div>
      </main>

      <Footer copyright={footerCopyright} developer={footerDeveloper} footerLinkUrl={footerLinkUrl} />
    </div>
  );
}
