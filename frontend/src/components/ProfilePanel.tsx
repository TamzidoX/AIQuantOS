import { useEffect, useState } from "react";

interface ProfilePanelProps {
  onClose?: () => void;
  onProfileUpdated?: (profile: { display_name: string | null; email: string }) => void;
}

interface ProfileData {
  id: string;
  email: string;
  display_name: string | null;
  phone_number: string | null;
  profile_picture_url: string | null;
  provider: string | null;
  provider_id: string | null;
  is_active: boolean;
}

interface UserGroupSummary {
  id: number;
  name: string;
  description: string | null;
  permissions: string[];
  is_admin: boolean;
  member_count: number;
}

export function ProfilePanel({ onClose, onProfileUpdated }: ProfilePanelProps) {
  const [profile, setProfile] = useState<ProfileData | null>(null);
  const [groups, setGroups] = useState<UserGroupSummary[]>([]);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");
  const [activeTab, setActiveTab] = useState<"profile" | "groups">("profile");
  const [form, setForm] = useState({
    display_name: "",
    email: "",
    phone_number: "",
    profile_picture_url: "",
    password: "",
  });

  const loadProfile = async () => {
    const token = typeof window !== "undefined" ? window.localStorage.getItem("ai_quant_token") : null;
    if (!token) {
      return;
    }
    const headers = { Authorization: `Bearer ${token}` };
    const [profileResponse, groupsResponse] = await Promise.all([
      fetch("/api/v1/accounts/me", { headers }),
      fetch("/api/v1/admin/me", { headers }),
    ]);
    if (profileResponse.ok) {
      const data = await profileResponse.json();
      setProfile(data);
      setForm((current) => ({
        ...current,
        display_name: data.display_name ?? "",
        email: data.email ?? "",
        phone_number: data.phone_number ?? "",
        profile_picture_url: data.profile_picture_url ?? "",
      }));
    }
    if (groupsResponse.ok) {
      const data = await groupsResponse.json();
      setGroups(data.groups ?? []);
    }
  };

  useEffect(() => {
    void loadProfile();
  }, []);

  const handleSave = async () => {
    setSaving(true);
    setMessage("");
    const token = typeof window !== "undefined" ? window.localStorage.getItem("ai_quant_token") : null;
    try {
      const response = await fetch("/api/v1/accounts/me", {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify({
          display_name: form.display_name,
          email: form.email,
          phone_number: form.phone_number,
          profile_picture_url: form.profile_picture_url,
          password: form.password || undefined,
        }),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) {
        throw new Error(data.detail || "Unable to update profile");
      }
      setProfile(data);
      onProfileUpdated?.({ display_name: data.display_name ?? null, email: data.email ?? form.email });
      setMessage("Profile updated successfully.");
      setForm((current) => ({ ...current, password: "" }));
      await loadProfile();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Unable to update profile.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <section className="rounded-2xl border border-surface-border bg-surface-elevated p-6 shadow-2xl">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h3 className="text-xl font-semibold text-white">User Profile</h3>
          <p className="mt-1 text-sm text-gray-400">Keep your profile details current and manage the groups that shape your workspace access.</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {onClose && (
            <button type="button" className="rounded border border-surface-border bg-surface px-3 py-2 text-sm text-gray-300" onClick={() => onClose()}>
              Back to workspace
            </button>
          )}
          <button type="button" className={`rounded px-3 py-2 text-sm ${activeTab === "profile" ? "bg-accent text-white" : "bg-surface text-gray-300"}`} onClick={() => setActiveTab("profile")}>Profile</button>
          <button type="button" className={`rounded px-3 py-2 text-sm ${activeTab === "groups" ? "bg-accent text-white" : "bg-surface text-gray-300"}`} onClick={() => setActiveTab("groups")}>Groups</button>
          {profile?.provider && (
            <span className="rounded-full bg-accent/20 px-3 py-1 text-xs font-medium uppercase tracking-[0.25em] text-accent">
              {profile.provider}
            </span>
          )}
        </div>
      </div>
      {message && (
        <div className="mt-4 rounded border border-accent/40 bg-accent/10 p-3 text-sm text-accent">{message}</div>
      )}
      <div className="mt-6 grid gap-6 lg:grid-cols-[0.9fr_1.1fr]">
        <div className="space-y-4 rounded-xl border border-surface-border bg-surface/70 p-4">
          <div className="flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-full bg-accent/20 text-lg font-semibold text-accent">
              {(profile?.display_name || profile?.email || "U").charAt(0).toUpperCase()}
            </div>
            <div>
              <p className="text-sm font-semibold text-white">{profile?.display_name || profile?.email || "Your profile"}</p>
              <p className="text-xs text-gray-400">{profile?.email || "No email yet"}</p>
            </div>
          </div>
          {activeTab === "groups" ? (
            <div className="rounded-lg border border-surface-border bg-surface p-3 text-sm text-gray-300">
              <p className="font-medium text-white">Assigned groups</p>
              {groups.length === 0 ? (
                <p className="mt-2 text-gray-400">No groups assigned yet.</p>
              ) : (
                <div className="mt-2 space-y-2">
                  {groups.map((group) => (
                    <div key={group.id} className="rounded border border-surface-border bg-surface/70 p-2">
                      <p className="text-sm font-medium text-white">{group.name}</p>
                      <p className="text-xs text-gray-400">{group.permissions.join(", ") || "No explicit permissions"}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <div className="rounded-lg border border-surface-border bg-surface p-3 text-sm text-gray-300">
              <p className="font-medium text-white">Account summary</p>
              <p className="mt-2">Provider: {profile?.provider || "local"}</p>
              <p className="mt-1">Phone: {profile?.phone_number || "Not provided"}</p>
              <p className="mt-1">Status: {profile?.is_active ? "Active" : "Inactive"}</p>
            </div>
          )}
        </div>
        {activeTab === "profile" ? (
          <div className="space-y-3">
          <label className="grid gap-2 text-sm text-gray-300">
            Display Name
            <input
              className="rounded border border-surface-border bg-surface p-2 text-white"
              value={form.display_name}
              onChange={(event) => setForm((current) => ({ ...current, display_name: event.target.value }))}
            />
          </label>
          <label className="grid gap-2 text-sm text-gray-300">
            Email
            <input
              type="email"
              className="rounded border border-surface-border bg-surface p-2 text-white"
              value={form.email}
              onChange={(event) => setForm((current) => ({ ...current, email: event.target.value }))}
            />
          </label>
          <label className="grid gap-2 text-sm text-gray-300">
            Phone Number
            <input
              className="rounded border border-surface-border bg-surface p-2 text-white"
              value={form.phone_number}
              onChange={(event) => setForm((current) => ({ ...current, phone_number: event.target.value }))}
              placeholder="+880..."
            />
          </label>
          <label className="grid gap-2 text-sm text-gray-300">
            Profile Picture URL
            <input
              className="rounded border border-surface-border bg-surface p-2 text-white"
              value={form.profile_picture_url}
              onChange={(event) => setForm((current) => ({ ...current, profile_picture_url: event.target.value }))}
              placeholder="https://..."
            />
          </label>
          <label className="grid gap-2 text-sm text-gray-300">
            Password
            <input
              type="password"
              className="rounded border border-surface-border bg-surface p-2 text-white"
              value={form.password}
              onChange={(event) => setForm((current) => ({ ...current, password: event.target.value }))}
              placeholder="Leave blank to keep current password"
            />
          </label>
            <button
              type="button"
              className="w-full rounded bg-accent px-4 py-2 font-medium text-white transition hover:bg-accent/90"
              onClick={() => void handleSave()}
              disabled={saving}
            >
              {saving ? "Saving..." : "Save Profile"}
            </button>
          </div>
        ) : (
          <div className="rounded-xl border border-surface-border bg-surface/70 p-4 text-sm text-gray-300">
            <p className="font-medium text-white">Group permissions overview</p>
            <p className="mt-2 text-gray-400">Your current groups determine which parts of the workspace and administration you can access.</p>
          </div>
        )}
      </div>
    </section>
  );
}
