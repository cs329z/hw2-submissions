# Starting environment: MiniGrid at pinned versions, the policy stub, a runner, and the interface notes.
# Same digest-pinned base image as the course example, so the build is reproducible.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

RUN pip install --no-cache-dir \
    minigrid==3.2.0 \
    gymnasium==1.4.0 \
    numpy==2.5.5 \
    pygame-ce==2.5.8 \
    cloudpickle==3.1.3 \
    Farama-Notifications==0.0.6 \
    typing_extensions==4.16.0

WORKDIR /app
COPY app/ /app/
