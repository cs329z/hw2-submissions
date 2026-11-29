FROM --platform=linux/amd64 python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

COPY requirements.txt /tmp/task-requirements.txt
RUN pip install --no-cache-dir -r /tmp/task-requirements.txt \
    && pip install --no-cache-dir torch==2.5.1+cpu --index-url https://download.pytorch.org/whl/cpu
ENV OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY miniengine /app/miniengine
COPY replay.py README.md /app/
COPY workloads /app/workloads
