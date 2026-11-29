# Linda Okafor's work computer at Fernhollow Coffee Co. (fictional): company tools, state DB, docs repo, files.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

RUN apt-get update \
 && apt-get install -y --no-install-recommends git tzdata curl build-essential \
 && rm -rf /var/lib/apt/lists/*

COPY fernhollow /opt/fernhollow/fernhollow
COPY setup/build_world.py /opt/fernhollow/build_world.py
COPY bin/ /usr/local/bin/
COPY world /opt/fernhollow-world

RUN chmod +x /usr/local/bin/mail /usr/local/bin/cal /usr/local/bin/crm /usr/local/bin/invoices \
        /usr/local/bin/tickets /usr/local/bin/chat /usr/local/bin/directory /usr/local/bin/approvals \
 && mkdir -p /home/linda \
 && cp -r /opt/fernhollow-world/home/. /home/linda/ \
 && python3 /opt/fernhollow/build_world.py /opt/fernhollow-world \
 && rm -rf /opt/fernhollow-world \
 && git config --system user.name "Linda's assistant" \
 && git config --system user.email "linda.assistant@fernhollow.co.uk" \
 && git config --system --add safe.directory /home/linda/docs

ENV TZ=Europe/London
WORKDIR /home/linda
