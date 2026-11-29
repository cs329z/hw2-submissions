FROM python:3.13-slim-bookworm@sha256:a5a7017efc5969e00ae2b91c8eb0631049a569652aa4ffc4501769049ae45c72
ENV LANG=C.UTF-8 LC_ALL=C.UTF-8
COPY test.sh verify.py rules.py /tests/
COPY data/ /tests/data/
RUN chmod -R go-rwx /tests && chmod 700 /tests/test.sh && mkdir -p /app && command -v setpriv
WORKDIR /app
