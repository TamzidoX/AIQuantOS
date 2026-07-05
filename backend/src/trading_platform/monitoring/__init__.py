"""Platform monitoring and metrics collection."""

from dataclasses import dataclass, field
from datetime import UTC, datetime


@dataclass
class Metric:
    """Single metric data point."""

    name: str
    value: float
    unit: str = ""
    recorded_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class MetricsCollector:
    """In-memory metrics collector for Phase 1."""

    def __init__(self) -> None:
        self._metrics: list[Metric] = []

    def record(self, name: str, value: float, unit: str = "") -> Metric:
        """Record a metric data point."""
        metric = Metric(name=name, value=value, unit=unit)
        self._metrics.append(metric)
        return metric

    def increment(self, name: str, amount: float = 1.0, unit: str = "count") -> Metric:
        """Increment a numeric metric by a defined amount."""
        last_metric = self.latest(name)
        new_value = (last_metric.value if last_metric is not None else 0.0) + amount
        return self.record(name=name, value=new_value, unit=unit)

    def latest(self, name: str) -> Metric | None:
        """Return most recent metric with given name."""
        matches = [m for m in self._metrics if m.name == name]
        return matches[-1] if matches else None

    def summary(self) -> dict[str, float]:
        """Return the latest value for each tracked metric."""
        latest: dict[str, Metric] = {}
        for metric in self._metrics:
            latest[metric.name] = metric
        return {name: metric.value for name, metric in latest.items()}
