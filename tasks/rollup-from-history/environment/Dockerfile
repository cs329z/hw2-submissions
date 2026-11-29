# The legacy program is compiled and run in a throwaway stage. Only the order logs and the reports it
# printed for them reach the agent's image: no binary, no source, no log generator.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337 AS build
RUN apt-get update && apt-get install -y --no-install-recommends gcc libc6-dev
COPY rollup.c make_history.py /src/
# -ffp-contract=off keeps floating-point results identical on x86-64 and arm64
RUN gcc -O2 -ffp-contract=off -o /src/rollup /src/rollup.c \
 && mkdir /history && python3 /src/make_history.py 1 60 /history \
 && for log in /history/*.txt; do /src/rollup "$log" > "${log%.txt}.report"; done

FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337
WORKDIR /app
COPY --from=build /history /app/history
