# Starting environment for health-claims-queue: a claims database, its CLI, the plan policy,
# and an inbox of prior-authorization and eligibility letters.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

WORKDIR /app

COPY plan_policy.md /app/plan_policy.md
COPY inbox/ /app/inbox/
COPY claims_cli.py /usr/local/bin/claims
COPY seed_data.py /tmp/seed_data.py

# Build the starting database, then remove the seed script so the agent
# works only through the database and the CLI.
RUN chmod 755 /usr/local/bin/claims \
    && python /tmp/seed_data.py /app/claims.db \
    && rm /tmp/seed_data.py
