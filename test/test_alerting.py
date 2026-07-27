from edgesense.alerting import AlertEngine, Threshold
from edgesense.models import TelemetryReading


def test_no_alert_within_bounds():
    engine = AlertEngine({"edge-01/dht22_temp": Threshold(low=10.0, high=35.0)})
    reading = TelemetryReading(node_id="edge-01", sensor="dht22_temp", value=22.0, unit="celsius")
    assert engine.check(reading) is None


def test_alert_above_threshold():
    engine = AlertEngine({"edge-01/dht22_temp": Threshold(low=10.0, high=35.0)})
    reading = TelemetryReading(node_id="edge-01", sensor="dht22_temp", value=40.0, unit="celsius")
    alert = engine.check(reading)
    assert alert is not None
    assert alert.direction == "above"
    assert alert.threshold == 35.0


def test_alert_below_threshold():
    engine = AlertEngine({"edge-01/dht22_temp": Threshold(low=10.0, high=35.0)})
    reading = TelemetryReading(node_id="edge-01", sensor="dht22_temp", value=2.0, unit="celsius")
    alert = engine.check(reading)
    assert alert is not None
    assert alert.direction == "below"


def test_unconfigured_sensor_never_alerts():
    engine = AlertEngine({})
    reading = TelemetryReading(node_id="edge-02", sensor="light", value=99999.0, unit="lux")
    assert engine.check(reading) is None
