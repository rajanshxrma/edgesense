"""Subscribes to the broker, validates each payload against TelemetryReading, records it in
the store, and runs it through the alert engine. Runs on paho-mqtt's own network thread via
loop_start() - the FastAPI app just starts it once at boot and never touches it again."""

from __future__ import annotations

import json
import logging

import paho.mqtt.client as mqtt
from pydantic import ValidationError

from edgesense.alerting import DEFAULT_THRESHOLDS, AlertEngine
from edgesense.models import TelemetryReading
from edgesense.store import store

logger = logging.getLogger("edgesense.mqtt")

TOPIC = "edgesense/+/+"  # edgesense/<node_id>/<sensor>

alert_engine = AlertEngine(DEFAULT_THRESHOLDS)


def _on_connect(client: mqtt.Client, userdata, flags, reason_code, properties=None):
    logger.info("connected to broker (rc=%s), subscribing to %s", reason_code, TOPIC)
    client.subscribe(TOPIC)


def _on_message(client: mqtt.Client, userdata, msg: mqtt.MQTTMessage):
    try:
        payload = json.loads(msg.payload.decode("utf-8"))
        reading = TelemetryReading(**payload)
    except (json.JSONDecodeError, ValidationError) as exc:
        logger.warning("dropped malformed payload on %s: %s", msg.topic, exc)
        return

    store.record(reading)
    alert = alert_engine.check(reading)
    if alert:
        logger.warning("ALERT: %s", alert.message)


def build_client(broker_host: str = "localhost", broker_port: int = 1883) -> mqtt.Client:
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = _on_connect
    client.on_message = _on_message
    client.connect(broker_host, broker_port, keepalive=60)
    return client
