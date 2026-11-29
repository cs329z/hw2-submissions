# The legacy scoring service, in its own container. The agent can send it datasets over HTTP
# but cannot read this container's files or memory. The build checks the scorer against the
# reference outputs, then removes the check.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337
WORKDIR /srv/legacy
COPY legacy.py server.py selftest.py /srv/legacy/
COPY selftest /srv/legacy/selftest
RUN python3 selftest.py python3 /srv/legacy/legacy.py /srv/legacy/selftest && rm -rf selftest selftest.py
EXPOSE 8000
HEALTHCHECK --interval=2s --timeout=3s --retries=30 \
  CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"
CMD ["python3", "server.py"]
