# Stage 1: build the original program, the one true awk (upstream release
# 20231127, the version Ubuntu 24.04 ships as original-awk 2023-11-27-1),
# from its C source. Only the binary reaches the final image. As in
# ProgramBench, the installed copy is statically linked, stripped and
# execute-only (mode 111), and the agent runs as an unprivileged user, so it
# can run awk but cannot read, disassemble or decompile it.
FROM python:3.12.16-trixie@sha256:5411fa1b302c43f510324381162b5f5d0d93b9ee2af538f09d944f0d290ee3cb AS build
COPY awk-src/ /src/
RUN cd /src && sh build.sh \
 && cc -O2 -static -s -o awk.dist awkgram.tab.c b.c main.c parse.c proctab.c tran.c lib.c run.c lex.c -lm

FROM python:3.12.16-trixie@sha256:5411fa1b302c43f510324381162b5f5d0d93b9ee2af538f09d944f0d290ee3cb
# Replace the image's default awk (mawk) with the original program.
RUN rm -f /usr/bin/mawk /etc/alternatives/awk /usr/bin/awk /usr/bin/nawk /etc/alternatives/nawk
COPY --from=build /src/awk.dist /usr/bin/awk
RUN chown root:root /usr/bin/awk && chmod 111 /usr/bin/awk && useradd -m -s /bin/bash agent
WORKDIR /app
COPY app/ /app/
RUN chown -R agent:agent /app
