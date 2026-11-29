FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337
RUN pip install --no-cache-dir markdown-it-py==4.2.0 mdurl==0.1.2
WORKDIR /app
COPY . /tests
RUN chmod -R u=rwX,go= /tests && mkdir -p /logs/verifier && chmod 700 /logs/verifier
