"""Publishes fake DHT22-shaped readings over MQTT so the whole pipeline (API, alerting,
Grafana) can be exercised without a physical ESP32 on hand. Mirrors edge_node.ino's payload
shape exactly.

Usage: python examples/simulate_sensor.py [--broker localhost] [--node edge-01]
"""

from __future__ import annotations

import argparse
import json
import random
import time

import paho.mqtt.client as mqtt


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--broker", default="localhost")
    parser.add_argument("--port", type=int, default=1883)
    parser.add_argument("--node", default="edge-01")
    parser.add_argument("--interval", type=float, default=5.0)
    args = parser.parse_args()

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.connect(args.broker, args.port)
    client.loop_start()

    temp = 22.0
    humidity = 45.0
    print(f"simulating node '{args.node}', publishing to {args.broker}:{args.port}, ctrl-c to stop")
    try:
        while True:
            # random walk, occasionally spike past the default alert thresholds on purpose
            temp += random.uniform(-1.5, 1.5)
            humidity += random.uniform(-3.0, 3.0)
            if random.random() < 0.05:
                temp += random.choice([-15, 15])

            for sensor, value, unit in (
                ("dht22_temp", round(temp, 2), "celsius"),
                ("dht22_humidity", round(max(0.0, min(100.0, humidity)), 2), "percent"),
            ):
                payload = {
                    "node_id": args.node,
                    "sensor": sensor,
                    "value": value,
                    "unit": unit,
                    "ts": time.time(),
                }
                topic = f"edgesense/{args.node}/{sensor}"
                client.publish(topic, json.dumps(payload))
                print(f"{topic} -> {payload}")

            time.sleep(args.interval)
    except KeyboardInterrupt:
        pass
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
