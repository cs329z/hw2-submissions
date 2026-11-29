FROM node:22.12.0-bookworm-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 git ca-certificates curl procps less \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY mixpanel-source /app/mixpanel-source
COPY app/ /app/

RUN git init -q \
    && git add -A \
    && git -c user.name=task -c user.email=task@example.com commit -qm "Initial task state"
