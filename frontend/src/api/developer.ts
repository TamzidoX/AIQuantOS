import type { DeveloperProfile } from "../types/developer";

export async function fetchDeveloperProfile(): Promise<DeveloperProfile> {
  const response = await fetch("/api/v1/platform/developer");
  if (!response.ok) {
    throw new Error(`Developer profile failed: ${response.status}`);
  }
  return response.json() as Promise<DeveloperProfile>;
}

export async function updateDeveloperProfile(payload: DeveloperProfile): Promise<DeveloperProfile> {
  const response = await fetch("/api/v1/platform/developer", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    throw new Error(`Developer profile update failed: ${response.status}`);
  }
  return response.json() as Promise<DeveloperProfile>;
}
