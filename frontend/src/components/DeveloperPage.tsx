import { useEffect, useState } from "react";
import { fetchDeveloperProfile, updateDeveloperProfile } from "../api/developer";
import type { DeveloperProfile } from "../types/developer";

const socialOptions = [
  { key: "github", label: "GitHub" },
  { key: "linkedin", label: "LinkedIn" },
  { key: "x", label: "X (Twitter)" },
  { key: "facebook", label: "Facebook" },
  { key: "website", label: "Website" },
];

const emptyProfile: DeveloperProfile = {
  name: "",
  role: "",
  summary: "",
  skills: [],
  research_interests: [],
  social_links: {},
  email: "",
  website: "",
  github: "",
  linkedin: "",
  portfolio: [],
};

export function DeveloperPage() {
  const [profile, setProfile] = useState<DeveloperProfile>(emptyProfile);
  const [message, setMessage] = useState<string>("");
  const [isSaving, setIsSaving] = useState(false);

  useEffect(() => {
    void fetchDeveloperProfile()
      .then(setProfile)
      .catch((error: Error) => setMessage(error.message));
  }, []);

  const handleChange = <K extends keyof DeveloperProfile>(field: K, value: DeveloperProfile[K]) => {
    setProfile((current) => ({ ...current, [field]: value }));
  };

  const handleSocialLinkChange = (key: string, value: string) => {
    setProfile((current) => ({
      ...current,
      social_links: { ...current.social_links, [key]: value },
    }));
  };

  const handlePortfolioChange = (index: number, field: "title" | "description", value: string) => {
    setProfile((current) => ({
      ...current,
      portfolio: current.portfolio.map((item, itemIndex) =>
        itemIndex === index ? { ...item, [field]: value } : item,
      ),
    }));
  };

  const addPortfolioItem = () => {
    setProfile((current) => ({
      ...current,
      portfolio: [...current.portfolio, { title: "New Project", description: "Project summary" }],
    }));
  };

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setIsSaving(true);
    setMessage("");
    try {
      const updated = await updateDeveloperProfile(profile);
      setProfile(updated);
      setMessage("Developer profile saved.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Unable to save profile.");
    } finally {
      setIsSaving(false);
    }
  };

  return (
    <div className="mx-auto flex w-full max-w-6xl flex-col gap-6 p-6">
      <div className="rounded-lg border border-surface-border bg-surface-elevated p-6">
        <h2 className="text-2xl font-semibold text-white">Developer Profile</h2>
        <p className="mt-2 text-sm text-gray-400">
          This content is editable from the browser and powers the public developer page.
        </p>
      </div>
      {message && (
        <div className="rounded border border-accent/40 bg-accent/10 p-3 text-sm text-accent">
          {message}
        </div>
      )}
      <form className="grid gap-6 lg:grid-cols-[1.2fr_0.8fr]" onSubmit={handleSubmit}>
        <section className="space-y-6 rounded-lg border border-surface-border bg-surface-elevated p-6">
          <div className="grid gap-4 md:grid-cols-2">
            <label className="grid gap-2 text-sm text-gray-300">
              Name
              <input
                className="rounded border border-surface-border bg-surface p-2 text-white"
                value={profile.name}
                onChange={(event) => handleChange("name", event.target.value)}
              />
            </label>
            <label className="grid gap-2 text-sm text-gray-300">
              Role
              <input
                className="rounded border border-surface-border bg-surface p-2 text-white"
                value={profile.role}
                onChange={(event) => handleChange("role", event.target.value)}
              />
            </label>
          </div>
          <label className="grid gap-2 text-sm text-gray-300">
            Biography / Summary
            <textarea
              className="min-h-32 rounded border border-surface-border bg-surface p-2 text-white"
              value={profile.summary}
              onChange={(event) => handleChange("summary", event.target.value)}
            />
          </label>
          <label className="grid gap-2 text-sm text-gray-300">
            Skills (comma separated)
            <input
              className="rounded border border-surface-border bg-surface p-2 text-white"
              value={profile.skills.join(", ")}
              onChange={(event) =>
                handleChange("skills", event.target.value.split(",").map((item) => item.trim()).filter(Boolean))
              }
            />
          </label>
          <label className="grid gap-2 text-sm text-gray-300">
            Research Interests (comma separated)
            <input
              className="rounded border border-surface-border bg-surface p-2 text-white"
              value={profile.research_interests.join(", ")}
              onChange={(event) =>
                handleChange(
                  "research_interests",
                  event.target.value.split(",").map((item) => item.trim()).filter(Boolean),
                )
              }
            />
          </label>
          <div className="grid gap-4 md:grid-cols-2">
            <label className="grid gap-2 text-sm text-gray-300">
              Email
              <input
                className="rounded border border-surface-border bg-surface p-2 text-white"
                value={profile.email}
                onChange={(event) => handleChange("email", event.target.value)}
              />
            </label>
            <label className="grid gap-2 text-sm text-gray-300">
              Website
              <input
                className="rounded border border-surface-border bg-surface p-2 text-white"
                value={profile.website}
                onChange={(event) => handleChange("website", event.target.value)}
              />
            </label>
          </div>
          <div className="grid gap-4 md:grid-cols-2">
            <label className="grid gap-2 text-sm text-gray-300">
              GitHub
              <input
                className="rounded border border-surface-border bg-surface p-2 text-white"
                value={profile.github}
                onChange={(event) => handleChange("github", event.target.value)}
              />
            </label>
            <label className="grid gap-2 text-sm text-gray-300">
              LinkedIn
              <input
                className="rounded border border-surface-border bg-surface p-2 text-white"
                value={profile.linkedin}
                onChange={(event) => handleChange("linkedin", event.target.value)}
              />
            </label>
          </div>
          <div className="rounded border border-surface-border bg-surface/70 p-4">
            <h3 className="text-sm font-semibold text-white">Social Links</h3>
            <div className="mt-3 grid gap-3 md:grid-cols-2">
              {socialOptions.map((option) => (
                <label key={option.key} className="grid gap-2 text-sm text-gray-300">
                  {option.label}
                  <input
                    className="rounded border border-surface-border bg-surface p-2 text-white"
                    value={profile.social_links[option.key] ?? ""}
                    onChange={(event) => handleSocialLinkChange(option.key, event.target.value)}
                  />
                </label>
              ))}
            </div>
          </div>
          <div className="rounded border border-surface-border bg-surface/70 p-4">
            <div className="mb-3 flex items-center justify-between">
              <h3 className="text-sm font-semibold text-white">Portfolio</h3>
              <button
                type="button"
                className="rounded border border-accent/40 px-3 py-1 text-sm text-accent"
                onClick={addPortfolioItem}
              >
                + Add
              </button>
            </div>
            <div className="space-y-3">
              {profile.portfolio.map((item, index) => (
                <div key={`${item.title}-${index}`} className="rounded border border-surface-border bg-surface p-3">
                  <label className="mb-2 grid gap-2 text-sm text-gray-300">
                    Project Title
                    <input
                      className="rounded border border-surface-border bg-surface p-2 text-white"
                      value={item.title}
                      onChange={(event) => handlePortfolioChange(index, "title", event.target.value)}
                    />
                  </label>
                  <label className="grid gap-2 text-sm text-gray-300">
                    Description
                    <textarea
                      className="min-h-20 rounded border border-surface-border bg-surface p-2 text-white"
                      value={item.description}
                      onChange={(event) => handlePortfolioChange(index, "description", event.target.value)}
                    />
                  </label>
                </div>
              ))}
            </div>
          </div>
        </section>
        <aside className="rounded-lg border border-surface-border bg-surface-elevated p-6">
          <h3 className="text-lg font-semibold text-white">Preview</h3>
          <div className="mt-4 rounded border border-surface-border bg-surface p-4">
            <p className="text-lg font-semibold text-white">{profile.name || "Developer Name"}</p>
            <p className="mt-1 text-sm text-accent">{profile.role || "Role"}</p>
            <p className="mt-3 text-sm text-gray-400">{profile.summary || "Summary will appear here."}</p>
            <div className="mt-4 flex flex-wrap gap-2">
              {profile.skills.slice(0, 6).map((skill) => (
                <span key={skill} className="rounded-full bg-accent/10 px-3 py-1 text-xs text-accent">
                  {skill}
                </span>
              ))}
            </div>
            {profile.research_interests.length > 0 && (
              <div className="mt-4">
                <p className="text-xs uppercase tracking-[0.25em] text-gray-500">Research</p>
                <div className="mt-2 flex flex-wrap gap-2">
                  {profile.research_interests.slice(0, 6).map((interest) => (
                    <span key={interest} className="rounded-full bg-slate-800 px-3 py-1 text-xs text-slate-300">
                      {interest}
                    </span>
                  ))}
                </div>
              </div>
            )}
            {profile.portfolio.length > 0 && (
              <div className="mt-4">
                <p className="text-xs uppercase tracking-[0.25em] text-gray-500">Selected Work</p>
                <div className="mt-2 space-y-2">
                  {profile.portfolio.slice(0, 3).map((project) => (
                    <div key={project.title} className="rounded border border-surface-border bg-slate-900/70 p-2">
                      <p className="text-sm font-medium text-white">{project.title}</p>
                      <p className="text-xs text-gray-400">{project.description}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
          <button
            className="mt-6 w-full rounded bg-accent px-4 py-2 font-medium text-white transition hover:bg-accent/90"
            type="submit"
            disabled={isSaving}
          >
            {isSaving ? "Saving..." : "Save Profile"}
          </button>
        </aside>
      </form>
    </div>
  );
}
