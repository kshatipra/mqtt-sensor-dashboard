"""Listens to the MQTT messages and offers the latest values to Prometheus on port 8000."""

import json
import math
import os

import paho.mqtt.client as mqtt
from prometheus_client import Counter, Gauge, start_http_server

TEMPERATURE = Gauge("room_temperature_celsius", "Latest temperature", ["sensor"])
HUMIDITY = Gauge("room_humidity_percent", "Latest humidity", ["sensor"])
ONLINE = Gauge("sensor_online", "1 if the sensor is connected", ["sensor"])
REJECTED = Counter("rejected_messages_total", "Messages that made no sense")


def number(value, low: float, high: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"not a number: {value!r}")
    if not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"out of range: {value}")
    return float(value)


def handle(topic: str, payload: bytes) -> None:
    """Topics look like sensors/lab/reading or sensors/lab/online."""
    try:
        _, sensor, kind = topic.split("/")
        if kind == "online":
            online = payload == b"1"
            ONLINE.labels(sensor).set(online)
            if not online:
                # Otherwise the dashboard would keep showing the last value as if it were new.
                TEMPERATURE.remove_by_labels({"sensor": sensor})
                HUMIDITY.remove_by_labels({"sensor": sensor})
        elif kind == "reading":
            data = json.loads(payload)
            temperature = number(data["temperature"], -50, 100)
            humidity = number(data["humidity"], 0, 100)
            TEMPERATURE.labels(sensor).set(temperature)
            HUMIDITY.labels(sensor).set(humidity)
        else:
            raise ValueError(f"unknown topic {topic}")
    except (ValueError, KeyError, TypeError) as error:
        REJECTED.inc()
        print(f"rejected {topic}: {error}", flush=True)


def main() -> None:
    start_http_server(8000)
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="exporter")
    # Subscribing here and not once at the start, so it also works after a reconnect.
    client.on_connect = lambda c, *_: c.subscribe("sensors/+/+", qos=1)
    client.on_message = lambda _client, _data, message: handle(message.topic, message.payload)
    client.connect_async(os.environ.get("MQTT_HOST", "localhost"))
    client.loop_forever(retry_first_connection=True)


if __name__ == "__main__":
    main()
