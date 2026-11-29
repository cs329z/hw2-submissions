# Legacy rating API sidecar. Its code never enters the agent's container.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337
WORKDIR /srv
COPY rating.py server.py /srv/
CMD ["python", "/srv/server.py"]
