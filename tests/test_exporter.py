import json

import pytest
from prometheus_client import REGISTRY

from exporter.exporter import handle


def value(name, sensor=None):
    return REGISTRY.get_sample_value(name, {"sensor": sensor} if sensor else {})


def send(sensor, **data):
    handle(f"sensors/{sensor}/reading", json.dumps(data).encode())


def test_reading_becomes_a_metric():
    send("lab", temperature=21.5, humidity=40)
    assert value("room_temperature_celsius", "lab") == 21.5
    assert value("room_humidity_percent", "lab") == 40


@pytest.mark.parametrize("payload", [
    b"not json",
    b"[]",
    b'{"temperature": 20}',
    b'{"temperature": "hot", "humidity": 40}',
    b'{"temperature": 900, "humidity": 40}',
    b'{"temperature": NaN, "humidity": 40}',
])
def test_bad_messages_are_counted_and_change_nothing(payload):
    send("cellar", temperature=10, humidity=50)
    before = value("rejected_messages_total")
    handle("sensors/cellar/reading", payload)
    assert value("rejected_messages_total") == before + 1
    assert value("room_temperature_celsius", "cellar") == 10


def test_offline_sensor_loses_its_old_values():
    send("attic", temperature=30, humidity=30)
    handle("sensors/attic/online", b"0")
    assert value("sensor_online", "attic") == 0
    assert value("room_temperature_celsius", "attic") is None


def test_offline_before_any_reading_is_fine():
    handle("sensors/new/online", b"0")
    assert value("sensor_online", "new") == 0
