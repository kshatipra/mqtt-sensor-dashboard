# MQTT sensor dashboard

Three simulated room sensors send temperature and humidity over MQTT. The values end up on a live Grafana dashboard.

![The dashboard with three sensors](docs/dashboard.png)

```
sensors --MQTT--> Mosquitto --MQTT--> exporter <--reads-- Prometheus <--reads-- Grafana
```

MQTT is a light protocol for small devices. A sensor sends its message to the broker (Mosquitto), and whoever is interested subscribes. The exporter translates between MQTT and Prometheus, which stores the history.

## Run it

You need Docker with about 3 GB of free disk space, mostly for Grafana.

```
docker compose up --build
```

Then open http://localhost:3000/d/rooms and wait half a minute for the first values. Prometheus is on http://localhost:9090, and its Alerts page shows three rules: server room too warm, sensor offline, exporter down.

To see a failure, stop the sensors the hard way:

```
docker compose kill sensors
```

The dashboard shows them as offline a few seconds later. This works through MQTT's "last will": each sensor leaves a message with the broker when it connects, and the broker sends it if the sensor disappears.

To remove everything again: `docker compose down --rmi all`

## The code

- `sensors/simulate.py`: the simulated sensors
- `exporter/exporter.py`: checks each message and keeps the latest values. A message that makes no sense, for example 900 °C, is counted and ignored.
- `config/`: the settings for the other programs, including the dashboard itself, so nothing has to be clicked together by hand

Tests for the exporter: `pip install -r requirements-dev.txt`, then `pytest`

## Limits

The broker has no password, which is fine only because nothing outside Docker can reach it. The alerts show up in Prometheus but are not sent anywhere, and the history is gone after `docker compose down`.
