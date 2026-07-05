export interface DeveloperProfile {
  name: string;
  role: string;
  summary: string;
  skills: string[];
  research_interests: string[];
  social_links: Record<string, string>;
  email: string;
  website: string;
  github: string;
  linkedin: string;
  portfolio: Array<{ title: string; description: string }>;
}
