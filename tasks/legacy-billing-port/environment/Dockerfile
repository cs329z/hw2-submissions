# Starting environment for legacy-billing-port.

# Build stage: compile the legacy tool to a native extension module. Its
# source never reaches the final image.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337 AS build
RUN apt-get update && apt-get install -y --no-install-recommends gcc libc6-dev binutils \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir cython==3.2.4 setuptools==80.9.0
WORKDIR /build
COPY legacy/legacy_billing.py .
RUN cythonize -3 -i legacy_billing.py \
    && strip --strip-unneeded legacy_billing.*.so \
    && mkdir out && mv legacy_billing.*.so out/

FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337
# Use the pinned tzdata wheel for time zone rules so results never depend on
# the host or base image's system zoneinfo.
ENV PYTHONTZPATH=""
RUN pip install --no-cache-dir pytest==8.3.5 tzdata==2025.2
COPY --from=build /build/out/ /opt/legacy/
COPY legacy/legacy-billing /usr/local/bin/legacy-billing
WORKDIR /app
COPY app/ /app/
RUN mkdir -p /app/port
