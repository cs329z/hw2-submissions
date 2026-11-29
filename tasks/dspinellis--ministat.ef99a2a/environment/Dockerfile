# ProgramBench cleanroom image for dspinellis/ministat @ ef99a2a.
#
# ProgramBench publishes one prebuilt `task_cleanroom_v6` image per task; all of them share the
# same base layers (Ubuntu 22.04, build-essential, Rust, Go, Python + pytest, tmux, an `agent`
# user) and differ only in the last layer, which puts the task's docs and its reference binary
# at /workspace. ministat is not a ProgramBench task, so we take an existing ProgramBench
# cleanroom image (cmatrix), drop its task-specific /workspace, and recreate that last layer
# for ministat the same way ProgramBench does:
#   - /workspace holds only the project's documentation, committed as "Initial commit";
#   - the reference binary is added afterwards as ./executable (untracked), owned by root and
#     execute-only (chmod 111).
# ProgramBench images are linux/amd64 only.
ARG PB_BASE=programbench/abishekvashok_1776_cmatrix.5c082c6:task_cleanroom_v6@sha256:e6c6758f3d63102bd19d779c091201b823a257e6abf015b623022b2bf72dd298

# ---- Build the reference binary with the project's own Makefile (thrown away afterwards) ----
# Release build (optimized, no -g), like ProgramBench's gold builds (e.g. cmatrix's build.sh uses
# CMAKE_BUILD_TYPE=Release). Overriding CFLAGS also drops upstream's -Werror.
FROM --platform=linux/amd64 ${PB_BASE} AS builder
RUN git clone https://github.com/dspinellis/ministat.git /build \
 && cd /build \
 && git checkout ef99a2aa057ca412aa63c294a719b6e544387abd \
 && make CFLAGS=-O2

# ---- Cleanroom: ProgramBench base layers + ministat's last layer ----
FROM --platform=linux/amd64 ${PB_BASE}
RUN rm -rf /workspace && mkdir /workspace
WORKDIR /workspace
# Documentation only (ministat's only doc file is README.md; the source is not copied).
COPY --from=builder /build/README.md /workspace/README.md
RUN git init -q && git add -A && git commit -q -m 'Initial commit' \
 && chown -R agent:agent /workspace
COPY --from=builder /build/ministat /workspace/executable
RUN chown root:root ./executable && chmod 111 ./executable
