FROM debian:trixie-slim@sha256:a72b4433de1cf7d6bae0c4cee74d0547f58601a643b3375f070c51600d63b6b2
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
      git ca-certificates build-essential pkg-config meson ninja-build \
      python3 python3-dev libboost-dev libboost-system-dev liblog4cplus-dev \
      libssl-dev libpcap-dev bison flex iproute2 procps less vim-tiny \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /opt
# Pinned Kea release. The upstream history is dropped so the tree is a plain
# snapshot; a fresh commit lets the agent use `git diff` on its own changes.
RUN git clone --depth 1 --branch Kea-3.0.3 https://gitlab.isc.org/isc-projects/kea.git \
    && cd kea && rm -rf .git && git init -q && git add -A \
    && git -c user.name=task -c user.email=task@example.com commit -qm "Kea 3.0.3 sources"
WORKDIR /opt/kea
RUN meson setup build --prefix=/usr/local \
    && meson compile -C build -j 4 \
    && meson install -C build && ldconfig \
    && mkdir -p /usr/local/var/run/kea /usr/local/var/lib/kea /usr/local/var/log/kea
