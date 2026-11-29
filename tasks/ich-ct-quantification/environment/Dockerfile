# Environment for the ich-ct-quantification task.
# Multi-architecture base image (pinned by digest) so the task runs natively on arm64 and amd64.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

# Tools the agent harness installs at setup time; pre-installing them keeps agent setup fast.
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl git build-essential \
    && rm -rf /var/lib/apt/lists/*

# Scientific Python stack for reading NIfTI images, with every dependency pinned
# (resolved identically for linux x86_64 and aarch64).
RUN pip install --no-cache-dir --no-deps \
    numpy==2.2.5 scipy==1.15.2 nibabel==5.3.2 packaging==26.3 typing-extensions==4.16.0

# Infrastructure only (not part of the task): the agent harness installs mini-SWE-agent
# with uv inside its fixed 360-second setup window, downloading about 80 packages each
# attempt; one attempt timed out on a slow download. Install the same uv version the
# harness uses and pre-download the same pinned packages (agent_install_pins.txt is
# copied from pinned_agent.py), then uninstall the tool so the agent environment stays
# clean. The harness's own install then reinstalls from this local cache.
COPY agent_install_pins.txt /tmp/agent_install_pins.txt
RUN pip install --no-cache-dir uv==0.7.13 \
    && UV_HTTP_TIMEOUT=300 uv tool install mini-swe-agent==2.4.6 --python 3.12 --overrides /tmp/agent_install_pins.txt \
    && uv tool uninstall mini-swe-agent \
    && rm /tmp/agent_install_pins.txt

WORKDIR /app
COPY cases/ /app/cases/
