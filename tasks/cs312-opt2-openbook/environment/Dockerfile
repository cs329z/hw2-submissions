# CS312 Optimization 2 outcome-prediction quiz, open-book variant.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

# Analysis tools a student would use on the result files (no GPU, no training).
RUN pip install --no-cache-dir numpy==2.2.5 pandas==2.2.3 scipy==1.15.3

WORKDIR /app
COPY materials/ /app/materials/
COPY quiz/ /app/quiz/
