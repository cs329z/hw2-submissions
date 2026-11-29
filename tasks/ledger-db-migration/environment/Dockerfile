# Ledgerly v1 -> v2 migration task environment.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

# sqlite3 CLI for exploring the snapshot; tzdata so zoneinfo always has a database.
RUN apt-get update \
    && apt-get install -y --no-install-recommends sqlite3 \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir tzdata==2025.2

WORKDIR /app
COPY app/ /app/

# Build the production snapshot deterministically and record the legacy billing
# engine's output for it, including the finance team's hand edits (MIGRATION.md
# 2.9). Then remove the build scripts so the agent works from the data and the
# spec, as it would in a real migration.
COPY generate_v1.py legacy_engine.py build_snapshot.py /tmp/build/
RUN mkdir -p /app/data \
    && python3 /tmp/build/build_snapshot.py /app/data/ledgerly_v1.db \
    && rm -rf /tmp/build
