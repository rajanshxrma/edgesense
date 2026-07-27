from edgesense.models import TelemetryReading
from edgesense.store import TelemetryStore


def _reading(value: float) -> TelemetryReading:
    return TelemetryReading(node_id="edge-01", sensor="dht22_temp", value=value, unit="celsius")


def test_latest_returns_most_recent():
    store = TelemetryStore()
    store.record(_reading(20.0))
    store.record(_reading(21.5))
    latest = store.latest("edge-01/dht22_temp")
    assert latest is not None
    assert latest.value == 21.5


def test_latest_none_when_empty():
    store = TelemetryStore()
    assert store.latest("edge-01/dht22_temp") is None


def test_history_respects_max_len():
    store = TelemetryStore(max_history=3)
    for v in range(5):
        store.record(_reading(float(v)))
    history = store.history("edge-01/dht22_temp")
    assert len(history) == 3
    assert [r.value for r in history] == [2.0, 3.0, 4.0]


def test_known_keys_tracks_distinct_sensors():
    store = TelemetryStore()
    store.record(_reading(20.0))
    store.record(
        TelemetryReading(node_id="edge-01", sensor="dht22_humidity", value=45.0, unit="percent")
    )
    assert set(store.known_keys()) == {"edge-01/dht22_temp", "edge-01/dht22_humidity"}
