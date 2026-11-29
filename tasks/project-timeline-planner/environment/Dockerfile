# Starting environment for project-timeline-planner: the project files in /app,
# the four simulation tools on PATH, and the packed messages in /opt/sim.
# Same pinned base as humaneval-0; no apt-get or pip, so it builds offline.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

WORKDIR /app
COPY app/ /app/
COPY bin/ /usr/local/bin/
COPY sim/ /opt/sim/
RUN chmod +x /usr/local/bin/clock /usr/local/bin/mail /usr/local/bin/wa /usr/local/bin/calendar
