FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

WORKDIR /app
COPY audit.py schema.sql sample.sql /app/
RUN python3 -c "import sqlite3; from pathlib import Path; db=sqlite3.connect('sample.sqlite'); db.executescript(Path('schema.sql').read_text()); db.executescript(Path('sample.sql').read_text()); db.commit()"
