# Starting environment: a marshmallow 4.3.1 checkout whose HEAD commit is the
# merge request under review (HEAD~1 is the unmodified 4.3.1 release).
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337

RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

# marshmallow's own test dependencies, pinned to the versions in its uv.lock.
RUN pip install --no-cache-dir \
    pytest==9.1.1 pluggy==1.6.0 iniconfig==2.3.0 packaging==26.2 simplejson==4.1.1

WORKDIR /app
COPY marshmallow/ /app/
COPY mr.patch mr-message.txt /tmp/

# Fixed identities and dates keep the commit history identical across builds.
RUN export GIT_COMMITTER_NAME="Release Snapshot" GIT_COMMITTER_EMAIL="release@example.com" \
    && git init -q -b main \
    && git add -A \
    && GIT_AUTHOR_NAME="Release Snapshot" GIT_AUTHOR_EMAIL="release@example.com" \
       GIT_AUTHOR_DATE="2026-08-08T12:00:00Z" GIT_COMMITTER_DATE="2026-08-08T12:00:00Z" \
       git commit -q -m "marshmallow 4.3.1" \
    && git apply /tmp/mr.patch \
    && git add -A \
    && GIT_AUTHOR_NAME="MR Author" GIT_AUTHOR_EMAIL="mr-author@example.com" \
       GIT_AUTHOR_DATE="2026-11-20T15:30:00Z" GIT_COMMITTER_DATE="2026-11-20T15:30:00Z" \
       git commit -q -F /tmp/mr-message.txt \
    && rm /tmp/mr.patch /tmp/mr-message.txt

# Import marshmallow from the checkout, so the agent's edits take effect immediately.
ENV PYTHONPATH=/app/src
