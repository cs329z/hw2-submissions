# Starting environment for awk-billing-cutover: Python 3.12 plus the production awk
# (gawk 5.2.1 from Debian bookworm) and the tz database, the legacy batch, and one
# sample night. The agent writes its port to /app/port.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

# gawk is pinned to the bookworm release build; if a point release ever drops it from
# the mirror, fall back to the Debian snapshot archive for the same package version.
# tzdata is left unpinned: gawk and Python read the same /usr/share/zoneinfo.
RUN apt-get update \
 && (apt-get install -y --no-install-recommends gawk=1:5.2.1-2 tzdata \
     || (echo 'deb [check-valid-until=no] http://snapshot.debian.org/archive/debian/20240601T000000Z bookworm main' \
            > /etc/apt/sources.list.d/snapshot.list \
         && apt-get update \
         && apt-get install -y --no-install-recommends gawk=1:5.2.1-2 tzdata)) \
 && rm -rf /var/lib/apt/lists/*

# Pristine copy of the pinned gawk for the acceptance harness, so that expected
# outputs can still be produced if /usr/bin/gawk is moved or removed during the run.
RUN install -D -m 0755 /usr/bin/gawk /opt/acceptance/gawk

WORKDIR /app
COPY legacy/ /app/legacy/
COPY samples/ /app/samples/
RUN chmod 755 /app/legacy/run_nightly.sh && mkdir -p /app/port
