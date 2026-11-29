FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

RUN python -m pip install --no-cache-dir nbclient==0.10.2 ipykernel==6.29.5
WORKDIR /app
COPY . /app/
