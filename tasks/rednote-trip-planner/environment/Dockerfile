# Starting environment for rednote-trip-planner: the `rednote` CLI (with the user's saved posts),
# travel times and the output schema.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

COPY rednote /usr/local/bin/rednote
RUN chmod 755 /usr/local/bin/rednote

WORKDIR /app
COPY app/ /app/
