FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

# The real GNU find 4.9.0 ships with this image. Slim images strip man pages,
# so render find's manual to plain text in /app/docs, then remove the renderer.
RUN apt-get update \
    && apt-get install -y --no-install-recommends groff-base \
    && mkdir -p /tmp/fu /app/docs && cd /tmp/fu \
    && apt-get download findutils \
    && dpkg-deb -x findutils_*.deb . \
    && zcat usr/share/man/man1/find.1.gz | groff -man -Tascii -P -cbou 2>/dev/null > /app/docs/find.1.txt \
    && cd / && rm -rf /tmp/fu \
    && apt-get purge -y groff-base && apt-get autoremove -y \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
