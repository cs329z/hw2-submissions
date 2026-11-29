FROM python:3.11-slim-bookworm

# tzdata is required: the task is specified in America/Los_Angeles, so
# zoneinfo / pandas must be able to resolve that zone offline.
RUN apt-get update \
 && apt-get install -y --no-install-recommends tzdata \
 && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir pandas==2.2.3

WORKDIR /app
COPY data /app/data
