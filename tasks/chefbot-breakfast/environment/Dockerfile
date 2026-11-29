# ChefBot symbolic kitchen: the robot API, the simulator and a practice runner.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

RUN pip install --no-cache-dir numpy==2.2.5 pyyaml==6.0.2
WORKDIR /app
COPY app/ /app/
