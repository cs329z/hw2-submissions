# Starting environment for the cash-reconciliation task.
# Same pinned base image as the course's humaneval-0 example; only the Python
# standard library is needed, so nothing is installed at build time.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

WORKDIR /app
COPY docs/ /app/docs/
COPY data/ /app/data/
RUN mkdir -p /app/output
