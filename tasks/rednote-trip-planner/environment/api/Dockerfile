# RedNote API service: holds the saved posts and the booking system. The agent's container
# can reach it only over the network (http://api:8080), not read its files.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

WORKDIR /srv
COPY server.py data.json /srv/
EXPOSE 8080
CMD ["python3", "-u", "/srv/server.py"]
