FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

WORKDIR /app
COPY app/ /app/
COPY production/ /srv/weather/
COPY history/rebuild_production.py /tmp/rebuild_production.py
RUN python /tmp/rebuild_production.py && rm /tmp/rebuild_production.py \
    && find /app -name __pycache__ -prune -exec rm -rf {} +
