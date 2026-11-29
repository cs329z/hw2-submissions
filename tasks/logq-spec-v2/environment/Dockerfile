# Starting environment for logq-spec-v2: the logq v1 codebase, the draft
# spec v2, and dashq (the dashboard's query engine) as a compiled binary.

# Build dashq. Only the stripped binary is copied into the task image.
FROM golang:1.26-bookworm@sha256:dc40a13b61304647ed7e5d581d246b86413dfc29d63c6d018310feb93cd98fc0 AS dashq
WORKDIR /src
COPY dashq/ ./
RUN CGO_ENABLED=0 GOFLAGS=-buildvcs=false go build -trimpath -ldflags="-s -w" -o /out/dashq .

FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337
COPY --from=dashq /out/dashq /usr/local/bin/dashq
WORKDIR /app
COPY app/ /app/
ENV PYTHONPATH=/app
RUN printf '#!/bin/sh\nexec python -m logq "$@"\n' > /usr/local/bin/logq \
    && chmod +x /usr/local/bin/logq /usr/local/bin/dashq
