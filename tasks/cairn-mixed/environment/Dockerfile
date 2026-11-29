FROM debian:bookworm-slim@sha256:734a72b3d6142a71993b4bc580ca01d8ca687f77a2c422d96a961d3376b179bc
RUN apt-get update && apt-get install -y --no-install-recommends python3 ca-certificates \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY cairn /app/cairn
COPY docs /app/docs
COPY public_tests /app/public_tests
COPY bench.py /app/bench.py
ENV PYTHONPATH=/app
