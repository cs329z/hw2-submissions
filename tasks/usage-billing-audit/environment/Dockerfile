# Stage 1: compile the legacy billing engine into a standalone executable.
# Neither its source nor an importable module reaches the agent's image.
FROM python:3.12.16-bookworm@sha256:4209fae09a3e20afd863e528bfddc235da5fd5977983e1996cd54cc9a72e6267 AS legacy-build
RUN pip install --no-cache-dir cython==3.3.1 setuptools==84.2.1
WORKDIR /build
COPY legacy/legacy_billing.py .
RUN cython --embed -3 legacy_billing.py -o legacy_billing.c \
    && gcc -O2 $(python3-config --includes) legacy_billing.c -o legacy-billing \
       $(python3-config --ldflags --embed) \
    && strip legacy-billing

# Stage 2: the agent's environment.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337
COPY --from=legacy-build /build/legacy-billing /usr/local/bin/legacy-billing
WORKDIR /app
COPY app/ /app/
