"""Three simulated room sensors that send their readings over MQTT every two seconds."""

import json
import math
import os
import random
import signal
import threading
import time

import paho.mqtt.client as mqtt

SENSORS = {"lab": 21.0, "server-room": 18.0, "storage": 15.0}  # name: usual temperature in °C
INTERVAL = 2.0


def reading(usual_temperature: float, seconds: float) -> dict:
    """The temperature goes slowly up and down by 2 degrees, with a bit of noise."""
    wave = 2.0 * math.sin(2 * math.pi * seconds / 300)
    return {
        "temperature": round(usual_temperature + wave + random.gauss(0, 0.1), 2),
        "humidity": round(45 - 3 * wave + random.gauss(0, 0.5), 1),
    }


def connect(name: str) -> mqtt.Client:
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"sensor-{name}")
    # Last will: if this sensor disappears without saying goodbye, the broker sends this for it.
    client.will_set(f"sensors/{name}/online", "0", qos=1, retain=True)
    client.on_connect = lambda c, *_: c.publish(f"sensors/{name}/online", "1", qos=1, retain=True)
    client.connect_async(os.environ.get("MQTT_HOST", "localhost"), keepalive=5)
    client.loop_start()
    return client


def main() -> None:
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    clients = {name: connect(name) for name in SENSORS}
    while not stop.is_set():
        for name, client in clients.items():
            client.publish(f"sensors/{name}/reading", json.dumps(reading(SENSORS[name], time.time())))
        stop.wait(INTERVAL)
    for name, client in clients.items():
        client.publish(f"sensors/{name}/online", "0", qos=1, retain=True).wait_for_publish(2)
        client.disconnect()


if __name__ == "__main__":
    main()
