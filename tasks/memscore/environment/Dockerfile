# The agent's container: the README, the sample data and memscore-legacy, a client for the
# legacy scoring service. The legacy scorer itself runs in its own container (legacy/, started
# by docker-compose.yaml), so none of its code is in this image.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337
COPY memscore-legacy /usr/local/bin/memscore-legacy
RUN chmod 755 /usr/local/bin/memscore-legacy
WORKDIR /app
COPY memscore /app/memscore
