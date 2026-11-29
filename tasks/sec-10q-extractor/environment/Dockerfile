# Starting environment: 12 real 10-Q filings (inline XBRL removed) and their answer key.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

RUN pip install --no-cache-dir beautifulsoup4==4.12.3 lxml==5.3.0 html5lib==1.1 pandas==2.2.3

WORKDIR /app
COPY filings/ /app/filings/
COPY answers.json /app/answers.json
