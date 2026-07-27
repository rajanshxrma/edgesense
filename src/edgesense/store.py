"""In-memory ring buffer per (node_id, sensor). Good enough for a live dashboard and recent
history; swap for a real time-series DB (InfluxDB/TimescaleDB) once there's more than a
handful of nodes or a need for retention past process restart."""

from __future__ import annotations

from collections import defaultdict, deque

from edgesense.models import TelemetryReading

MAX_HISTORY = 500


class TelemetryStore:
    def __init__(self, max_history: int = MAX_HISTORY):
        self._history: dict[str, deque[TelemetryReading]] = defaultdict(
            lambda: deque(maxlen=max_history)
        )

    def record(self, reading: TelemetryReading) -> None:
        self._history[reading.topic_key].append(reading)

    def latest(self, topic_key: str) -> TelemetryReading | None:
        bucket = self._history.get(topic_key)
        return bucket[-1] if bucket else None

    def history(self, topic_key: str) -> list[TelemetryReading]:
        return list(self._history.get(topic_key, []))

    def known_keys(self) -> list[str]:
        return list(self._history.keys())


store = TelemetryStore()
