# Agent environment: the simulated NOR flash chip, the spec, and a stub store (stdlib only).
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337
WORKDIR /app
COPY app/ /app/
# The verifier runs the store as `nobody`, so /app must be world-readable whatever the
# file modes in the build context are.
RUN chmod -R a+rX /app
