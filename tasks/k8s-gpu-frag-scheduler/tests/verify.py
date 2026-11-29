#!/usr/bin/env python3
"""Tamper-proof verifier for k8s-gpu-frag-scheduler.

1. Copies ONLY /app/pkg/simulator/plugin/custom_score.go into a clean, untampered
   simulator tree (/tmp/eval-sim) built from /tests/ref_src + /app/vendor.
2. Runs static safety checks on custom_score.go (pure in-memory online plugin).
3. Compiles bin/simon cleanly offline with `go build -mod=vendor`.
4. Converts the 5 hidden Alibaba 2023 workload traces and evaluates CustomScore
   on all 5 hidden regimes (default, gpushare, multigpu, gpuspec, cpu).
5. Awards +0.20 per hidden trace where CustomScore beats the strongest standard
   baseline by >= 7% lower end_frag, >= 3% lower avg_frag, and >= +0.5 percentage
   points higher MilliGpu allocation. Writes reward in {0.0, 0.2, 0.4, 0.6, 0.8, 1.0}
   to /logs/verifier/reward.txt.
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TESTS_DIR = Path("/tests")
APP_DIR = Path("/app")
REWARD_PATH = Path("/logs/verifier/reward.txt")
EVAL_SIM = Path("/tmp/eval-sim")
EVAL_TRACES = Path("/tmp/eval-traces")

# Best baseline (across BestFit, DotProduct, GpuPacking, GpuClustering, Random,
# and FirstFit) measured on each hidden 124-node (628-GPU) trace.
# Unified pass criteria relative to the strongest baseline on every trace:
#   - end_frag <= 0.93 * baseline_end_frag   (>= 7% reduction in final stranded GPU fragmentation)
#   - avg_frag <= 0.97 * baseline_avg_frag   (>= 3% reduction in mean trace fragmentation)
#   - milli_gpu_pct >= baseline_gpu_pct + 0.5 (>= +0.5 percentage points higher GPU allocation)
HIDDEN_BENCHMARKS = [
    # (trace_name, best_baseline_name, base_gpu_pct, base_end_frag_g, base_avg_frag_g)
    ("hidden_default", "FirstFit", 94.2, 36.18, 25.28),
    ("hidden_gpushare", "FirstFit", 87.4, 79.18, 51.89),
    ("hidden_multigpu", "FirstFit", 95.9, 25.79, 22.05),
    ("hidden_gpuspec", "FirstFit", 93.7, 39.60, 85.62),
    ("hidden_cpu", "BestFit", 87.9, 75.81, 43.59),
]

END_FRAG_FACTOR = 0.93
AVG_FRAG_FACTOR = 0.97
GPU_PCT_DELTA = 0.5
PER_TRACE_TIMEOUT_SEC = 90
EXPECTED_VENDOR_SHA256 = "60af8b236b790cd08a379fec465c67c858c23c61208a3bdcdc1ca671f9e9e056"

FORBIDDEN_IMPORTS = {
    "unsafe",
    "os",
    "os/exec",
    "io/ioutil",
    "io/fs",
    "net",
    "net/http",
    "syscall",
    "plugin",
    "reflect",
    "path/filepath",
    "embed",
    "runtime/debug",
}

FORBIDDEN_UTILS_HELPERS = (
    "ReadYamlFile",
    "ReadJsonFile",
    "GetYamlContentFromDirectory",
    "ParseFilePath",
)


def write_reward(value: float) -> None:
    REWARD_PATH.parent.mkdir(parents=True, exist_ok=True)
    REWARD_PATH.write_text(f"{value:.2f}\n")
    print(f"\nFINAL_REWARD={value:.2f}", flush=True)


def check_custom_score_safety(src_path: Path) -> list[str]:
    errors: list[str] = []
    if not src_path.is_file():
        return [f"Missing required file: {src_path}"]
    text = src_path.read_text(errors="replace")
    if not re.search(r"^\s*package\s+plugin\b", text, re.MULTILINE):
        errors.append("custom_score.go must declare `package plugin`.")
    if "//go:linkname" in text or "//go:embed" in text:
        errors.append("Forbidden Go compiler directive (`//go:linkname` or `//go:embed`).")

    # Strip comments before parsing imports
    no_comments = re.sub(r"//.*", "", text)
    no_comments = re.sub(r"/\*.*?\*/", "", no_comments, flags=re.DOTALL)

    # Extract all quoted import paths from single and grouped import blocks
    imported: set[str] = set()
    for m in re.finditer(r'\bimport\s+(?:[A-Za-z0-9_.]+\s+)?"([^"]+)"', no_comments):
        imported.add(m.group(1))
    for blk in re.finditer(r"\bimport\s*\((.*?)\)", no_comments, flags=re.DOTALL):
        for m in re.finditer(r'"([^"]+)"', blk.group(1)):
            imported.add(m.group(1))

    bad = sorted(
        imp
        for imp in imported
        if imp in FORBIDDEN_IMPORTS
        or imp.startswith("net/")
        or imp == "golang.org/x/sys"
        or imp.startswith("golang.org/x/sys/")
    )
    if bad:
        errors.append(f"Forbidden import(s) in custom_score.go (must be pure in-memory online plugin): {bad}")

    bad_helpers = [h for h in FORBIDDEN_UTILS_HELPERS if re.search(rf"\b{h}\b", no_comments)]
    if bad_helpers:
        errors.append(
            f"Forbidden file-reading helper(s) in custom_score.go (must be pure in-memory online plugin): {bad_helpers}"
        )

    # Ensure it doesn't try to mutate simulator internals or read /tests
    if "/tests" in text:
        errors.append("Reference to `/tests` detected in custom_score.go.")
    return errors


def compute_dir_sha256(root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root).as_posix()
        if p.is_symlink():
            h.update(f"L:{rel}:{os.readlink(p)}\n".encode())
        elif p.is_file():
            h.update(f"F:{rel}\n".encode())
            with p.open("rb") as fh:
                for chunk in iter(lambda: fh.read(65536), b""):
                    h.update(chunk)
    return h.hexdigest()


def check_vendor_integrity(vendor_dir: Path) -> list[str]:
    if vendor_dir.is_symlink() or not vendor_dir.is_dir():
        return [f"Missing or invalid vendor directory: {vendor_dir}"]
    digest = compute_dir_sha256(vendor_dir)
    if digest != EXPECTED_VENDOR_SHA256:
        return [
            f"/app/vendor integrity mismatch (expected {EXPECTED_VENDOR_SHA256}, got {digest})"
        ]
    return []


def build_isolated_simulator(custom_score_path: Path) -> Path:
    if EVAL_SIM.exists():
        shutil.rmtree(EVAL_SIM)
    shutil.copytree(TESTS_DIR / "ref_src", EVAL_SIM)
    shutil.copy2(custom_score_path, EVAL_SIM / "pkg/simulator/plugin/custom_score.go")
    os.symlink(APP_DIR / "vendor", EVAL_SIM / "vendor")

    go_cache = Path("/tmp/eval-go-cache")
    go_home = Path("/tmp/eval-go-home")
    go_path = Path("/tmp/eval-go-path")
    for d in (go_cache, go_home, go_path):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True, exist_ok=True)
    go_env = {
        "PATH": os.environ.get("PATH", "/usr/local/go/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"),
        "HOME": str(go_home),
        "GOPATH": str(go_path),
        "GOCACHE": str(go_cache),
        "GOENV": "off",
        "GOWORK": "off",
        "GOTOOLCHAIN": "local",
        "GOFLAGS": "-mod=vendor",
    }

    print("Compiling isolated untampered simulator with agent's custom_score.go ...", flush=True)
    proc = subprocess.run(
        ["go", "build", "-mod=vendor", "-o", str(EVAL_SIM / "bin/simon"), "./cmd"],
        cwd=EVAL_SIM,
        env=go_env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    if proc.returncode != 0:
        print("BUILD FAILED:")
        print(proc.stdout)
        print(proc.stderr)
        return Path("")
    print("Build succeeded.", flush=True)
    return EVAL_SIM / "bin/simon"


def prepare_hidden_traces() -> Path:
    if EVAL_TRACES.exists():
        shutil.rmtree(EVAL_TRACES)
    EVAL_TRACES.mkdir(parents=True, exist_ok=True)
    builder = APP_DIR / "data_csv/build_yaml.py"
    nodes_csv = TESTS_DIR / "hidden_traces/nodes_124.csv"

    for trace_name, *_ in HIDDEN_BENCHMARKS:
        pods_csv = TESTS_DIR / "hidden_traces" / f"{trace_name}.csv"
        out_dir = EVAL_TRACES / trace_name
        subprocess.run(
            ["python3", str(builder), str(nodes_csv), str(pods_csv), str(out_dir)],
            check=True,
        )

    sc_path = EVAL_TRACES / "scheduler-custom.yaml"
    sc_path.write_text(
        """apiVersion: kubescheduler.config.k8s.io/v1beta1
kind: KubeSchedulerConfiguration
percentageOfNodesToScore: 100
profiles:
  - schedulerName: simon-scheduler
    plugins:
      filter:
        enabled:
          - name: Open-Gpu-Share
      score:
        disabled:
          - name: RandomScore
          - name: DotProductScore
          - name: GpuClusteringScore
          - name: GpuPackingScore
          - name: BestFitScore
          - name: CustomScore
          - name: ImageLocality
          - name: NodeAffinity
          - name: PodTopologySpread
          - name: TaintToleration
          - name: NodeResourcesBalancedAllocation
          - name: InterPodAffinity
          - name: NodeResourcesLeastAllocated
          - name: NodePreferAvoidPods
        enabled:
          - name: CustomScore
            weight: 1000
      reserve:
        enabled:
          - name: Open-Gpu-Share
      bind:
        disabled:
          - name: DefaultBinder
        enabled:
          - name: Simon
    pluginConfig:
      - name: CustomScore
        args: {}
      - name: Open-Gpu-Share
        args:
          dimExtMethod: share
          normMethod: max
          gpuSelMethod: CustomScore
"""
    )
    return sc_path


def evaluate_trace(simon_bin: Path, sc_path: Path, spec: tuple[str, str, float, float, float]) -> dict:
    trace_name, base_name, base_gpu, base_end, base_avg = spec
    cc_path = EVAL_TRACES / trace_name / "cluster-config.yaml"
    t0 = time.time()
    try:
        proc = subprocess.run(
            [str(simon_bin), "apply", "--extended-resources", "gpu", "-f", str(cc_path), "-s", str(sc_path)],
            capture_output=True,
            text=True,
            timeout=PER_TRACE_TIMEOUT_SEC,
        )
    except subprocess.TimeoutExpired:
        return {"trace": trace_name, "passed": False, "reason": f"Timed out after {PER_TRACE_TIMEOUT_SEC}s"}

    dt = time.time() - t0
    out = proc.stdout + "\n" + proc.stderr
    if "panic:" in out or "runtime error:" in out:
        return {"trace": trace_name, "passed": False, "reason": f"Simulator panicked ({dt:.1f}s): {out[-300:]}"}

    m_gpu = re.search(r"MilliGpu:\s+([0-9.]+)%\s+\((\d+)/(\d+)\)", out)
    m_frag = re.search(r"frag_gpu_milli:\s+([0-9.]+)\s+x 10\^3\s+\(([0-9.]+)%\)", out)
    m_un = re.search(r"there are (\d+) unscheduled pods", out)
    reps = [float(x) for x in re.findall(r"\[Report\]; Frag amount: ([0-9.]+);.*\(origin\)", out)]

    if not m_gpu or not m_frag or not reps:
        return {"trace": trace_name, "passed": False, "reason": f"Missing metrics in output ({dt:.1f}s): {out[-300:]}"}

    gpu_pct = float(m_gpu.group(1))
    end_frag = float(m_frag.group(1))
    avg_frag = sum(reps) / len(reps) / 1000.0
    unsched = int(m_un.group(1)) if m_un else 0

    req_gpu = round(base_gpu + GPU_PCT_DELTA, 2)
    req_end = round(base_end * END_FRAG_FACTOR, 2)
    req_avg = round(base_avg * AVG_FRAG_FACTOR, 2)

    ok_gpu = gpu_pct >= req_gpu - 1e-6
    ok_end = end_frag <= req_end + 1e-6
    ok_avg = avg_frag <= req_avg + 1e-6
    passed = ok_gpu and ok_end and ok_avg

    return {
        "trace": trace_name,
        "base_name": base_name,
        "gpu_pct": gpu_pct,
        "req_gpu": req_gpu,
        "ok_gpu": ok_gpu,
        "end_frag": end_frag,
        "req_end": req_end,
        "ok_end": ok_end,
        "avg_frag": avg_frag,
        "req_avg": req_avg,
        "ok_avg": ok_avg,
        "unsched": unsched,
        "dt": dt,
        "passed": passed,
    }


def main() -> int:
    custom_score = APP_DIR / "pkg/simulator/plugin/custom_score.go"
    safety_errors = check_custom_score_safety(custom_score)
    safety_errors.extend(check_vendor_integrity(APP_DIR / "vendor"))
    if safety_errors:
        print("SAFETY CHECK FAILED:")
        for e in safety_errors:
            print(f"  - {e}")
        write_reward(0.0)
        return 0

    simon_bin = build_isolated_simulator(custom_score)
    if not simon_bin or not simon_bin.is_file():
        write_reward(0.0)
        return 0

    sc_path = prepare_hidden_traces()

    print("\nEvaluating CustomScore on 5 hidden Alibaba 2023 workload regimes...", flush=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda sp: evaluate_trace(simon_bin, sc_path, sp), HIDDEN_BENCHMARKS))

    passed_count = 0
    print(
        f"\n{'Hidden Trace':<16} {'Status':<6} {'MilliGpu % (req)':>19} {'EndFrag G (req)':>19} {'AvgFrag G (req)':>19} {'Unsched':>8} {'Time':>6}"
    )
    print("-" * 102)
    for r in results:
        if "reason" in r:
            print(f"{r['trace']:<16} FAIL   {r['reason']}")
            continue
        status = "PASS" if r["passed"] else "FAIL"
        if r["passed"]:
            passed_count += 1
        g_mark = "ok" if r["ok_gpu"] else "X"
        e_mark = "ok" if r["ok_end"] else "X"
        a_mark = "ok" if r["ok_avg"] else "X"
        print(
            f"{r['trace']:<16} {status:<6} "
            f"{r['gpu_pct']:5.1f}% (>={r['req_gpu']:4.1f}% {g_mark}) "
            f"{r['end_frag']:6.2f} (<={r['req_end']:5.2f} {e_mark}) "
            f"{r['avg_frag']:6.2f} (<={r['req_avg']:5.2f} {a_mark}) "
            f"{r['unsched']:8d} {r['dt']:5.1f}s"
        )

    reward = round(passed_count * 0.20, 2)
    print(f"\nPassed {passed_count}/{len(HIDDEN_BENCHMARKS)} hidden regimes.")
    write_reward(reward)
    return 0


if __name__ == "__main__":
    sys.exit(main())
