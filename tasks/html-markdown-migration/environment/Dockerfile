FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337
RUN apt-get update && apt-get install -y --no-install-recommends curl build-essential git && rm -rf /var/lib/apt/lists/*
COPY agent-pins.txt /opt/agent-pins.txt
RUN curl --retry 3 --connect-timeout 30 --max-time 120 -LsSf https://astral.sh/uv/0.7.13/install.sh -o /tmp/install-uv.sh && sh /tmp/install-uv.sh && UV_HTTP_TIMEOUT=120 UV_CONCURRENT_DOWNLOADS=4 /root/.local/bin/uv tool install mini-swe-agent==2.4.6 --python 3.12 --overrides /opt/agent-pins.txt
ENV PATH="/root/.local/bin:${PATH}"
RUN uv pip install --system markdown-it-py==4.2.0 mdurl==0.1.2
WORKDIR /app
COPY SPEC.md semantic_check.py test_public.py /app/
COPY examples /app/examples
COPY submission /app/submission
