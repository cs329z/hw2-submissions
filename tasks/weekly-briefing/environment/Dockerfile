# The student's laptop: a plain Python box. Their accounts are web services in the "campus" container.
FROM python:3.12.16-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337
# Pre-install what the agent harness installs at setup (curl, build tools, git, uv 0.7.13), then
# disable the Debian package sources so the harness's own "apt-get update && apt-get install"
# finishes instantly instead of depending on the speed of the Debian mirrors. The agent still has
# normal internet access (pip, uv, curl); re-enable apt with:
#   mv /etc/apt/sources.list.d/debian.sources.disabled /etc/apt/sources.list.d/debian.sources
RUN sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list.d/debian.sources \
 && apt-get update \
 && apt-get install -y --no-install-recommends curl build-essential git ca-certificates \
 && rm -rf /var/lib/apt/lists/* \
 && mv /etc/apt/sources.list.d/debian.sources /etc/apt/sources.list.d/debian.sources.disabled
COPY --from=ghcr.io/astral-sh/uv:0.7.13@sha256:6c1e19020ec221986a210027040044a5df8de762eb36d5240e382bc41d7a9043 /uv /uvx /usr/local/bin/
# Pre-install the course's pinned mini-swe-agent (same version, Python and pins the harness uses) so the
# harness's own install step is a no-op on slow networks. Other agents are unaffected.
COPY mini-swe-agent-pins.txt /tmp/mini-swe-agent-pins.txt
RUN uv tool install "mini-swe-agent==2.4.6" --python 3.12 --overrides /tmp/mini-swe-agent-pins.txt \
 && /root/.local/bin/mini-swe-agent --help >/dev/null
COPY app/ /app/
RUN mkdir -p /app/output
WORKDIR /app
