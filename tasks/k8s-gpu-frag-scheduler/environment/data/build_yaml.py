#!/usr/bin/env python3
"""Convert node and pod CSV traces into Kubernetes YAML + simon cluster-config YAML (stdlib only)."""

from __future__ import annotations

import csv
import sys
from pathlib import Path


def write_nodes_yaml(nodes_csv: Path, out_path: Path) -> None:
    with open(nodes_csv) as f:
        nodes = list(csv.DictReader(f))
    blocks = []
    for i, r in enumerate(nodes):
        name = f"node-{i:04d}"
        gpu = int(r["gpu"])
        cpu = int(r["cpu_milli"])
        mem = int(r["memory_mib"])
        model = r["model"].strip()
        blocks.append(
            f"""apiVersion: v1
kind: Node
metadata:
  labels:
    alibabacloud.com/gpu-card-model: {model}
    beta.kubernetes.io/os: linux
    kubernetes.io/hostname: {name}
    kubernetes.io/os: linux
  name: {name}
status:
  allocatable:
    alibabacloud.com/gpu-count: '{gpu}'
    alibabacloud.com/gpu-milli: '{gpu * 1000}'
    cpu: {cpu}m
    memory: {mem}Mi
    pods: '1001'
  capacity:
    alibabacloud.com/gpu-count: '{gpu}'
    alibabacloud.com/gpu-milli: '{gpu * 1000}'
    cpu: {cpu}m
    memory: {mem}Mi
    pods: '1001'
"""
        )
    out_path.write_text("\n---\n\n".join(blocks))


def write_pods_yaml(pods_csv: Path, out_path: Path) -> None:
    with open(pods_csv) as f:
        pods = list(csv.DictReader(f))
    blocks = []
    for i, r in enumerate(pods):
        name = f"pod-{i:04d}"
        cpu = int(r["cpu_milli"])
        mem = int(r["memory_mib"])
        num_gpu = int(r["num_gpu"])
        gpu_milli = int(r["gpu_milli"])
        gpu_spec = (r.get("gpu_spec") or "").strip()

        ann_lines = []
        if num_gpu > 0:
            gm = gpu_milli if 0 < gpu_milli <= 1000 else (1000 if gpu_milli > 1000 else 0)
            ann_lines.append(f"    alibabacloud.com/gpu-count: '{num_gpu}'")
            ann_lines.append(f"    alibabacloud.com/gpu-milli: '{gm}'")
            if gpu_spec:
                spec_clean = "|".join(x for x in gpu_spec.split("|") if x)
                if spec_clean:
                    ann_lines.append(f"    alibabacloud.com/gpu-card-model: {spec_clean}")

        ann_block = "  annotations:\n" + "\n".join(ann_lines) + "\n" if ann_lines else ""
        blocks.append(
            f"""apiVersion: v1
kind: Pod
metadata:
{ann_block}  name: {name}
  namespace: paib-gpu
spec:
  containers:
  - image: tensorflow:latest
    imagePullPolicy: Always
    name: main
    resources:
      limits:
        cpu: {cpu}m
        memory: {mem}Mi
      requests:
        cpu: {cpu}m
        memory: {mem}Mi
  dnsPolicy: Default
  restartPolicy: OnFailure
"""
        )
    out_path.write_text("\n---\n\n".join(blocks))


def write_cluster_config(cluster_dir: Path, out_path: Path) -> None:
    out_path.write_text(
        f"""apiVersion: simon/v1alpha1
kind: Config
metadata:
  name: simon-cluster-config
spec:
  cluster:
    customConfig: {cluster_dir}
  customConfig:
    shufflePod: false
    workloadTuningConfig:
      ratio: 0
      seed: 42
    typicalPodsConfig:
      isInvolvedCpuPods: false
      podPopularityThreshold: 95
      isConsideredGpuResWeight: false
"""
    )


def main() -> None:
    if len(sys.argv) != 4:
        sys.exit("Usage: build_yaml.py <nodes.csv> <pods.csv> <out_dir>")
    nodes_csv = Path(sys.argv[1])
    pods_csv = Path(sys.argv[2])
    out_dir = Path(sys.argv[3])
    cluster_dir = out_dir / "cluster"
    cluster_dir.mkdir(parents=True, exist_ok=True)
    write_nodes_yaml(nodes_csv, cluster_dir / "nodes.yaml")
    write_pods_yaml(pods_csv, cluster_dir / "pods.yaml")
    write_cluster_config(cluster_dir, out_dir / "cluster-config.yaml")


if __name__ == "__main__":
    main()
