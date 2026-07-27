"""FastAPI ingestion service. Starts the MQTT subscriber on the paho network thread at
startup, exposes REST endpoints over the in-memory store, and serves /metrics for Prometheus.

Run locally: uvicorn edgesense.main:app --reload
Run the full stack (broker + this + prometheus + grafana): docker/docker-compose.yml
"""

from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from prometheus_client import CONTENT_TYPE_LATEST, Gauge, generate_latest
from starlette.responses import Response

from edgesense.models import TelemetryReading
from edgesense.mqtt_subscriber import build_client
from edgesense.store import store

READING_GAUGE = Gauge(
    "edgesense_reading", "Latest sensor reading", ["node_id", "sensor", "unit"]
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    broker_host = os.environ.get("EDGESENSE_BROKER_HOST", "localhost")
    broker_port = int(os.environ.get("EDGESENSE_BROKER_PORT", "1883"))
    client = build_client(broker_host, broker_port)
    client.loop_start()
    yield
    client.loop_stop()
    client.disconnect()


app = FastAPI(title="edgesense", version="0.1.0", lifespan=lifespan)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "known_nodes": len(store.known_keys())}


@app.get("/telemetry/nodes")
def nodes() -> list[str]:
    return store.known_keys()


@app.get("/telemetry/{node_id}/{sensor}/latest", response_model=TelemetryReading)
def latest(node_id: str, sensor: str) -> TelemetryReading:
    reading = store.latest(f"{node_id}/{sensor}")
    if reading is None:
        raise HTTPException(status_code=404, detail="no readings yet for this node/sensor")
    READING_GAUGE.labels(node_id=node_id, sensor=sensor, unit=reading.unit).set(reading.value)
    return reading


@app.get("/telemetry/{node_id}/{sensor}/history", response_model=list[TelemetryReading])
def history(node_id: str, sensor: str) -> list[TelemetryReading]:
    return store.history(f"{node_id}/{sensor}")


@app.get("/metrics")
def metrics() -> Response:
    for key in store.known_keys():
        reading = store.latest(key)
        if reading:
            READING_GAUGE.labels(
                node_id=reading.node_id, sensor=reading.sensor, unit=reading.unit
            ).set(reading.value)
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
