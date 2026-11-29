# Agent environment for "binary-bomb-vm": an x86-64 Ubuntu image containing only the stripped bomb binary.
# The bomb's source (../bomb-src) is deliberately NOT copied into the image.
FROM --platform=linux/amd64 ubuntu:24.04@sha256:73b999393d07f2bf65a40373778a44dc9a6d54ad7718d29247d8ff9413c4d6a8
RUN apt-get update \
    && apt-get install -y --no-install-recommends binutils file python3 gcc libc6-dev \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY bomb /app/bomb
RUN chmod +x /app/bomb
