FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl git ca-certificates \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir pytest==8.3.4

WORKDIR /app
COPY docs/ /app/docs/
COPY examples/ /app/examples/
COPY paycalc.py /app/paycalc.py
RUN mkdir -p /app/tests
