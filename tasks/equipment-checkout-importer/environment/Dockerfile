FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

WORKDIR /app
COPY checkout/ /app/checkout/
COPY uploads/ /app/uploads/
COPY catalog.csv /app/catalog.csv
COPY README.md /app/README.md
RUN mkdir -p /app/data
ENV PYTHONPATH=/app
