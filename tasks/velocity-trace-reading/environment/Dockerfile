# Environment for the velocity-trace-reading task: four line-chart images, their descriptions, and image-analysis tools.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir numpy==2.1.3 scipy==1.14.1 pillow==11.0.0 pytesseract==0.3.13

WORKDIR /app
COPY charts/ /app/charts/
COPY charts.json /app/charts.json
RUN mkdir -p /app/output
