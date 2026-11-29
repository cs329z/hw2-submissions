# Starting environment for drug-exposure-eras: synthetic pharmacy claims databases.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

RUN apt-get update \
    && apt-get install -y --no-install-recommends sqlite3 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY pharmacy.db /app/pharmacy.db
COPY examples/ /app/examples/

# Production-scale database (deterministic, about 550k records), built here so
# it does not need to be committed. The generator is removed afterwards.
COPY generate_data.py /tmp/generate_data.py
RUN python /tmp/generate_data.py /app/pharmacy_large.db 31337 40000 && rm /tmp/generate_data.py
