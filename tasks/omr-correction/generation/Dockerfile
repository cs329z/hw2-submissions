# Offline asset generator (NOT the task environment). Renders the scores with
# LilyPond, degrades it into a scan, and runs homr on it. See generate.sh.
FROM python:3.12-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends lilypond \
    libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir "homr[cpu]==0.7.1" pillow numpy
# Bake model weights into the image so runs are offline and identical.
RUN homr --init
WORKDIR /work
