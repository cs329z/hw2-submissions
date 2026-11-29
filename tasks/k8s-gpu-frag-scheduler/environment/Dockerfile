FROM golang:1.20-bookworm@sha256:9fa9101141c01e9440216d32eb2b380b3c3079bea07aeab3546020cc91b3662c

RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    python3 \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Fetch pinned upstream Alibaba/HKUST Kubernetes GPU-sharing simulator commit,
# then strip git history, FGD implementation, paper experiment logs, and raw traces.
RUN git init . \
    && git remote add origin https://github.com/hkust-adsl/kubernetes-scheduler-simulator.git \
    && git fetch --depth 1 origin 8f3d6417353c5083c6d56617f255fadd8dc306bc \
    && git checkout FETCH_HEAD \
    && rm -rf .git pkg/simulator/plugin/fgd_score.go pkg/utils/frag_test.go experiments data example scripts README.md

# Overlay stripped simulator sources (replaces FGDScore with online-only CustomScore)
COPY sim_overlay/ /app/

# Starter CustomScorePlugin stub (compiles cleanly; agent implements algorithm here)
COPY custom_score.go /app/pkg/simulator/plugin/custom_score.go

# Scheduler configuration files (CustomScore + 5 baselines)
COPY configs/ /app/configs/

# Visible dev CSV traces (1 representative trace per workload family) + converter
COPY data/ /app/data_csv/
RUN mkdir -p /app/data \
    && for name in dev_default dev_gpushare dev_multigpu dev_gpuspec dev_cpu; do \
         python3 /app/data_csv/build_yaml.py /app/data_csv/nodes_124.csv /app/data_csv/${name}.csv /app/data/${name}; \
       done

# Evaluation helper script for local iteration
COPY scripts/run_eval.py /app/scripts/run_eval.py
RUN chmod +x /app/scripts/run_eval.py

# Pre-build bin/simon to warm the Go build cache (subsequent builds take ~2s)
RUN go build -mod=vendor -o /app/bin/simon ./cmd
