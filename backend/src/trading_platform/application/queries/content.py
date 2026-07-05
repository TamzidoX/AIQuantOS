"""Queries for editable platform content."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class GetDeveloperProfileQuery:
    """Fetch the developer profile for the public page."""

    pass
