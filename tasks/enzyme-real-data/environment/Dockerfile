FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

# Pinned so the fitting stack is identical on every build.
RUN pip install --no-cache-dir numpy==2.2.6 scipy==1.14.1

WORKDIR /app
COPY app/ /app/
RUN mkdir -p /app/submission
ENV PYTHONDONTWRITEBYTECODE=1
