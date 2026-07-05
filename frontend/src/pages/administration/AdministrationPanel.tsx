import { useState } from "react";
import { AdminPage } from "../AdminPage";
import { DeveloperPage as DeveloperPageContent } from "../../components/DeveloperPage";
import { SiteSetupPage } from "./SiteSetupPage";

interface AdministrationPanelProps {
  displayName: string;
  onLogout: () => void;
}

const tabs = [
  { key: "dashboard", label: "Administration" },
  { key: "siteSetup", label: "Site Setup" },
  { key: "developer", label: "Developer Tools" },
];

type ActiveTab = (typeof tabs)[number]["key"];

export function AdministrationPanel({ displayName, onLogout }: AdministrationPanelProps) {
  const [activeTab, setActiveTab] = useState<ActiveTab>("dashboard");

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <div className="border-b border-slate-700 bg-slate-900/90 px-6 py-4 backdrop-blur">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-2xl font-semibold">Administration Panel</h1>
            <p className="text-sm text-slate-400">Signed in as {displayName}</p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              className="rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-200 transition hover:bg-slate-800"
              onClick={onLogout}
            >
              Sign out
            </button>
          </div>
        </div>
      </div>

      <div className="flex flex-col gap-6 p-6">
        <div className="flex flex-wrap gap-3">
          {tabs.map((tab) => (
            <button
              key={tab.key}
              type="button"
              onClick={() => setActiveTab(tab.key)}
              className={`rounded-2xl px-4 py-2 text-sm font-semibold transition ${
                activeTab === tab.key ? "bg-accent text-slate-950" : "bg-slate-900 text-slate-300 hover:bg-slate-800"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {activeTab === "dashboard" ? (
          <AdminPage />
        ) : activeTab === "siteSetup" ? (
          <SiteSetupPage />
        ) : (
          <DeveloperPageContent />
        )}
      </div>
    </div>
  );
}
