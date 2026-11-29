FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

# Install evaluation tooling during the image build, outside Harbor's short
# per-attempt agent-setup deadline. These are the provided agent's exact pins.
COPY --from=ghcr.io/astral-sh/uv:0.7.13@sha256:6c1e19020ec221986a210027040044a5df8de762eb36d5240e382bc41d7a9043 /uv /uvx /usr/local/bin/
RUN apt-get update && apt-get install -y --no-install-recommends curl build-essential git \
    && rm -rf /var/lib/apt/lists/*
ENV PATH="/root/.local/bin:${PATH}"
ENV UV_HTTP_TIMEOUT=600 UV_HTTP_RETRIES=5 UV_CONCURRENT_DOWNLOADS=2
COPY agent-pins.txt /tmp/mini-swe-agent-pins.txt
RUN --mount=type=cache,target=/root/.cache/uv \
    uv tool install mini-swe-agent==2.4.6 --python 3.12 --overrides /tmp/mini-swe-agent-pins.txt

ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
COPY requirements.txt /tmp/ik-requirements.txt
RUN uv pip install --system --requirement /tmp/ik-requirements.txt
WORKDIR /app
COPY . /app/
