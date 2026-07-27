"""Threshold-based alerting. Deliberately not a rules DSL - a small dict of
(node_id, sensor) -> (low, high) bounds is enough for a handful of real sensors, and it's
easy to see exactly what will fire just by reading the config."""

from __future__ import annotations

from dataclasses import dataclass

from edgesense.models import Alert, TelemetryReading


@dataclass(frozen=True)
class Threshold:
    low: float | None = None
    high: float | None = None


class AlertEngine:
    def __init__(self, thresholds: dict[str, Threshold]):
        self._thresholds = thresholds

    def check(self, reading: TelemetryReading) -> Alert | None:
        bound = self._thresholds.get(reading.topic_key)
        if bound is None:
            return None
        if bound.high is not None and reading.value > bound.high:
            return Alert(
                node_id=reading.node_id,
                sensor=reading.sensor,
                value=reading.value,
                threshold=bound.high,
                direction="above",
            )
        if bound.low is not None and reading.value < bound.low:
            return Alert(
                node_id=reading.node_id,
                sensor=reading.sensor,
                value=reading.value,
                threshold=bound.low,
                direction="below",
            )
        return None


DEFAULT_THRESHOLDS = {
    "edge-01/dht22_temp": Threshold(low=10.0, high=35.0),
    "edge-01/dht22_humidity": Threshold(low=20.0, high=80.0),
}
