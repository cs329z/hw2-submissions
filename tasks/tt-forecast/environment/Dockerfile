# Starting environment for tt-forecast: a Python workstation with the match history.
# No results for the upcoming matches are in this image.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

RUN pip install --no-cache-dir pandas==3.1.0 numpy==2.5.4

WORKDIR /app
COPY data/ /app/data/
RUN mkdir -p /app/output
