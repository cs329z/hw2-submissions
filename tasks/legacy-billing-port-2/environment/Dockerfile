# Stage 1: compile the legacy billing engine. The source never reaches the
# task image; the agent only gets the stripped, statically linked binary.
FROM alpine:3.20@sha256:d9e853e87e55526f6b2917df91a2115c36dd7c696a35be12163d44e6e2a4b6bc AS build
RUN apk add --no-cache gcc musl-dev
COPY legacy/billcalc.c /src/billcalc.c
RUN gcc -O2 -ffp-contract=off -static -s -o /src/billcalc /src/billcalc.c

# Stage 2: the environment the agent works in.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

# The agent works as an unprivileged user (see [agent] user in task.toml). The
# binary is execute-only for it, so the engine can be run but not read, copied,
# or disassembled: its rules have to be recovered from its behavior.
RUN useradd --create-home --shell /bin/bash agent

WORKDIR /app/legacy
WORKDIR /app
COPY --from=build --chown=root:root --chmod=0111 /src/billcalc /app/legacy/billcalc
COPY legacy/samples.csv /app/legacy/samples.csv
RUN chown agent:agent /app
