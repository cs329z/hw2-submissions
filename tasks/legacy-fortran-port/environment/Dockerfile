# Starting environment for the legacy Fortran port task.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

RUN apt-get update \
    && apt-get install -y --no-install-recommends gfortran-12 \
    && ln -s /usr/bin/gfortran-12 /usr/local/bin/gfortran \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir numpy==2.2.5

WORKDIR /app
COPY legacy /app/legacy
# Strict IEEE arithmetic, no optimisation: the same flags on every platform.
RUN cd /app/legacy \
    && gfortran -std=legacy -O0 -ffp-contract=off -fwrapv -w -o gagred gagred.f
