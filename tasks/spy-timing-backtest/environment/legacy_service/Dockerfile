# The legacy backtester, running as a service in its own container.
# The agent's container can reach it over HTTP but cannot see its files.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337 AS build
RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc libc6-dev \
    && rm -rf /var/lib/apt/lists/*
COPY bt.c /src/bt.c
# No fast-math and no FMA contraction, so results are the same IEEE-754 doubles
# on every machine.
RUN gcc -O2 -fno-fast-math -ffp-contract=off -s -o /src/bt /src/bt.c -lm

FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337
COPY --from=build /src/bt /opt/legacy/bt
COPY server.py /opt/legacy/server.py
EXPOSE 8080
CMD ["python", "/opt/legacy/server.py"]
