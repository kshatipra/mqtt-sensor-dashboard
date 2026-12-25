# One image for the sensors and the exporter. docker-compose.yml decides which one starts.
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY sensors sensors
COPY exporter exporter
USER nobody
