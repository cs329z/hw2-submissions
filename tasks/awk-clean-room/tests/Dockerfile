# Fresh grading container, separate from the agent's container. It receives
# only the agent's /app/clean directory. It has the same toolchain as the
# agent's image (Python 3.12, gcc, g++, make) but no awk of any kind.
FROM python:3.12.16-trixie@sha256:5411fa1b302c43f510324381162b5f5d0d93b9ee2af538f09d944f0d290ee3cb
RUN rm -f /usr/bin/mawk /etc/alternatives/awk /usr/bin/awk /usr/bin/nawk /etc/alternatives/nawk
COPY . /tests/
RUN mkdir -p /app/clean
WORKDIR /app
