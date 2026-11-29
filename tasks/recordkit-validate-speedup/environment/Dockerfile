FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

RUN pip install --no-cache-dir pytest==8.3.3

WORKDIR /workspace
COPY workspace /workspace
RUN python -m pytest -q -p no:cacheprovider tests && find /workspace -name __pycache__ -prune -exec rm -rf {} +
