# Mock campus web services (Canvas, Ed, Gmail, Granola, print, calendar). All data fictional.
# Runs as its own container so the agent can reach the APIs but not read the data behind them.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337
RUN pip install --no-cache-dir pypdf==4.3.1
COPY server.py /srv/server.py
COPY data/ /srv/data/
EXPOSE 80
CMD ["python", "/srv/server.py"]
