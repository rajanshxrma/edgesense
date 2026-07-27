"""Telemetry payload schema shared by the MQTT subscriber, the API, and the firmware's own
JSON encoding on the ESP32 side (see firmware/edge_node/edge_node.ino for the matching struct)."""

from __future__ import annotations

import time

from pydantic import BaseModel, Field


class TelemetryReading(BaseModel):
    node_id: str = Field(..., description="ESP32 device id, e.g. 'edge-01'")
    sensor: str = Field(..., description="Sensor type, e.g. 'dht22_temp', 'dht22_humidity'")
    value: float
    unit: str
    ts: float = Field(default_factory=time.time, description="Unix timestamp, seconds")

    @property
    def topic_key(self) -> str:
        return f"{self.node_id}/{self.sensor}"


class Alert(BaseModel):
    node_id: str
    sensor: str
    value: float
    threshold: float
    direction: str  # "above" or "below"
    ts: float = Field(default_factory=time.time)

    @property
    def message(self) -> str:
        return (
            f"{self.node_id}/{self.sensor} = {self.value} "
            f"({self.direction} threshold {self.threshold})"
        )
