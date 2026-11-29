# Environment for tally-port: the agent gets the compiled `tally` binary, its
# manual and sample inputs, but not the source.

# --- Build stage: compile the reference implementation into a native binary.
# Cython --embed turns tally.py into C with an embedded interpreter, so the
# final image contains no Python source or bytecode for the agent to read.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337 AS build

RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc libc6-dev \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir Cython==3.1.2

# strip_names.py renames the source's own identifiers first, as a release
# build would strip symbols; only messages and library names stay visible.
WORKDIR /build
COPY tally.py strip_names.py ./
RUN mkdir out && python3 strip_names.py tally.py > out/tally.py \
    && cd out && cython -3 --embed --no-docstrings tally.py -o tally.c \
    && gcc -O2 -s $(python3-config --includes) tally.c -o tally $(python3-config --ldflags --embed) \
    && ./tally --round=0 x; test $? -eq 2

# --- Runtime stage: the agent's starting environment.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

COPY --from=build /build/out/tally /app/bin/tally
COPY MANUAL.md /app/MANUAL.md
COPY samples/ /app/samples/
WORKDIR /app
