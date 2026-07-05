"""Dashboard layout and widget configuration."""

from dataclasses import dataclass, field
from enum import StrEnum


class PanelType(StrEnum):
    """Dockable dashboard panel types."""

    CHART = "chart"
    ORDER_BOOK = "order_book"
    POSITIONS = "positions"
    WATCHLIST = "watchlist"
    AI_INSIGHTS = "ai_insights"


@dataclass
class PanelConfig:
    """Configuration for a dockable dashboard panel."""

    id: str
    panel_type: PanelType
    title: str
    x: int = 0
    y: int = 0
    width: int = 4
    height: int = 3


@dataclass
class DashboardLayout:
    """User dashboard layout with dockable panels."""

    name: str
    theme: str = "dark"
    panels: list[PanelConfig] = field(default_factory=list)
