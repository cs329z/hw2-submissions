# The reference implementation is compiled in a builder stage and is the only
# thing that survives into the runtime image: the agent gets the stripped
# binary, never the source.
FROM ubuntu:24.04 AS builder

RUN apt-get update \
 && apt-get install -y --no-install-recommends gcc libc6-dev binutils \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /build
COPY src/mangle.c ./mangle.c
RUN cc -O2 -std=c11 -Wall -Wextra -DNO_ENCODE -o mangle mangle.c \
 && strip --strip-all mangle


FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

# Verifier dependencies are installed here, never fetched at verification time.
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      python3 \
      binutils \
      file \
      xxd \
      less \
      ca-certificates \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY --from=builder /build/mangle /app/ref/mangle
RUN chmod 0755 /app/ref/mangle

COPY manpage.1 /app/manpage.1
COPY manpage.txt /app/manpage.txt
COPY samples/ /app/samples/

RUN mkdir -p /usr/local/share/man/man1 \
 && cp /app/manpage.1 /usr/local/share/man/man1/mangle.1

WORKDIR /app
