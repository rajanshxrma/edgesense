# edgesense

![License](https://img.shields.io/badge/license-MIT-blue)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![Board](https://img.shields.io/badge/board-ESP32-orange)

A sensor telemetry pipeline: ESP32 firmware for a DHT22 publishes over MQTT, a FastAPI
service ingests and validates every reading, a small threshold engine logs anything out of
range, and Grafana shows each sensor live. Not a simulation stapled
onto a demo - the firmware is a real Arduino sketch meant to run on real hardware, and the
service side is built to keep working whether the data is coming from one board on a desk or
a handful of them scattered around a room.

## Why

A lot of "IoT" portfolio projects stop at "microcontroller blinks an LED and prints to serial."
That's real, but it's not the part that's actually hard about hardware-in-the-loop systems -
the hard part is everything downstream: getting a reading off a flaky sensor without crashing
the ingestion path, deciding what "out of range" means and alerting on it without either
spamming or staying silent, and giving a human a dashboard that reflects what a real device is
doing right now, not what it was doing five minutes ago. That's the gap this project closes -
the embedded side is honest (real firmware, real MQTT), and the service side is
built the way a telemetry pipeline that mattered would actually be built.

## Architecture

```mermaid
flowchart LR
    A[ESP32 + DHT22] -- MQTT publish --> B[Mosquitto broker]
    B -- subscribe --> C[FastAPI ingestion service]
    C --> D[In-memory store]
    C --> E[Alert engine]
    C -- /metrics --> F[Prometheus]
    F --> G[Grafana]
```

- **`firmware/edge_node/edge_node.ino`** - Arduino sketch for the ESP32. Reads a DHT22
  temperature/humidity sensor and publishes each reading as JSON to
  `edgesense/<node_id>/<sensor>`.
- **`src/edgesense/mqtt_subscriber.py`** - subscribes to the broker, validates every payload
  against a pydantic schema, drops anything malformed instead of crashing the process.
- **`src/edgesense/store.py`** - a per-(node, sensor) ring buffer. No database yet on purpose -
  this is the right amount of persistence for a handful of nodes, and swapping in a real
  time-series DB later is a contained change, not a rewrite.
- **`src/edgesense/alerting.py`** - a small, readable threshold table. Not a rules DSL - you
  can see exactly what will fire by reading the config.
- **`src/edgesense/main.py`** - the FastAPI app: REST endpoints over the store, `/metrics` for
  Prometheus, MQTT subscriber started on FastAPI's own lifespan hook.
- **`monitoring/`** - a real Prometheus scrape config and a real Grafana dashboard JSON, not
  screenshots.

## Running it without hardware

No ESP32 on hand yet? `examples/simulate_sensor.py` publishes the exact same payload shape the
real firmware does, including occasional threshold-breaking spikes, so the whole pipeline -
ingestion, alerting, Grafana - can be exercised end to end without a board.

```bash
docker compose -f docker/docker-compose.yml up
python examples/simulate_sensor.py
```

Grafana comes up at `localhost:3000`, Prometheus at `localhost:9090`, the API at
`localhost:8000` (try `/health`, `/telemetry/nodes`, `/telemetry/edge-01/dht22_temp/latest`).

## Running it with real hardware

1. Flash `firmware/edge_node/edge_node.ino` to an ESP32 (Arduino IDE or `arduino-cli`), after
   filling in your WiFi credentials and broker address at the top of the file.
2. Wire a DHT22: data pin to GPIO 4, VCC to 3V3, GND to GND.
3. `docker compose -f docker/docker-compose.yml up` (the board just needs the broker reachable
   on your network - point `MQTT_BROKER` in the sketch at whatever host is running mosquitto).

## Development

```bash
pip install -e ".[dev]"
pytest
ruff check src test
```

## Status

Early - the core pipeline (firmware -> MQTT -> ingestion -> threshold check -> Grafana) is all
here, and the simulator can stand in for the board. Next: a real time-series backend once there's more than a couple of nodes to
track, and a second sensor type beyond the DHT22 to prove the schema actually generalizes.

If you found this useful, consider starring the repo. It helps other people find it.
