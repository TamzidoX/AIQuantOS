"""Commands for editing platform content."""

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True, slots=True)
class UpdateDeveloperProfileCommand:
    """Update the developer profile payload exposed by the public UI."""

    name: str
    role: str
    summary: str
    skills: list[str] = field(default_factory=list)
    research_interests: list[str] = field(default_factory=list)
    social_links: dict[str, str] = field(default_factory=dict)
    email: str = ""
    website: str = ""
    github: str = ""
    linkedin: str = ""
    portfolio: list[dict[str, Any]] = field(default_factory=list)
