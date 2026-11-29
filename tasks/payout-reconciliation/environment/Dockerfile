# Starting environment: the legacy reconciliation script, its runbook, and 30 days of data.
# Same pinned base image as the course's humaneval-0 task. The task itself needs only Python's standard library.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

# Harbor's mini-SWE-agent setup apt-installs these on every attempt, with a 360 s limit. Several attempts at once
# timed out in that step (pilot 2), so they are installed once here instead.
RUN apt-get update && apt-get install -y --no-install-recommends curl build-essential git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY app/ /app/
