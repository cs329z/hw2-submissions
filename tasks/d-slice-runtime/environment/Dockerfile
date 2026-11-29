FROM ubuntu:22.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc make python3 gcc-x86-64-linux-gnu libc6-dev \
    libc6-dev-amd64-cross qemu-user \
    && rm -rf /var/lib/apt/lists/*
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl ca-certificates git patch binutils \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app/submission
COPY docs/ /app/docs/
COPY submission/ /app/submission/
COPY public/ /app/public/
