# The agent's starting environment for spy-timing-backtest.
# Base image pinned by digest; Python packages pinned by version.
# The legacy backtester is NOT in this image: it runs in a separate service
# container (see docker-compose.yaml and legacy_service/).
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337
RUN pip install --no-cache-dir numpy==2.5.4 pandas==3.1.0
WORKDIR /app
COPY data/ /app/data/
COPY client/bt /app/legacy/bt
RUN chmod +x /app/legacy/bt && mkdir -p /app/results
