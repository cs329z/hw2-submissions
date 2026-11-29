# Starting environment for the demand-feature pipeline task.
#
# The contractor's demand-feature pipeline is gone entirely -- no code
# survives. The environment holds only the specification and the visible
# exports (March-November 2026, the past year) with the surviving sample
# output in data/expected.csv, so the agent can check its own pipeline
# against the sample. Multi-arch base pinned by digest.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

WORKDIR /app
COPY data/ /app/data/
COPY FEATURE_SPEC.md /app/FEATURE_SPEC.md
