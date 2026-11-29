# Agent environment for carrier-rate-replica. The legacy API runs in a separate
# container (see docker-compose.yaml) reachable at http://legacy-rates:8080.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337
WORKDIR /app
COPY app/ /app/
