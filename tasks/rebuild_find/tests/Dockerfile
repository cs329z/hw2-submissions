# Separate verifier container: a clean copy of the same image (with the real
# GNU find, which the verifier runs first and then deletes), plus the tests.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

COPY . /tests/
RUN chmod +x /tests/test.sh
