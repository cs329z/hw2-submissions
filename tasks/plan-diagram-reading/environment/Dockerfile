# Environment for plan-diagram-reading: the diagram, the task list and
# ordinary Python image tools plus the tesseract OCR program.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337
# curl, build-essential, git and uv are what the agent scaffold installs when a
# run starts. Having them in the image already keeps that start-up step short
# and less dependent on download speed at run time.
RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr ca-certificates curl build-essential git \
    && rm -rf /var/lib/apt/lists/*
RUN curl -LsSf https://astral.sh/uv/0.7.13/install.sh | sh
ENV PATH="/root/.local/bin:${PATH}"
RUN pip install --no-cache-dir numpy==2.1.3 pandas==2.2.3 scipy==1.14.1 pillow==11.0.0 \
    opencv-python-headless==4.10.0.84 matplotlib==3.9.2 pytesseract==0.3.13 \
    scikit-image==0.24.0 networkx==3.4.2

WORKDIR /app
COPY plan/ /app/plan/
RUN mkdir -p /app/output
