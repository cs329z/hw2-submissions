# Online Kubernetes GPU-Sharing Scheduler Plugin

## Background

You are working with a Kubernetes GPU-sharing cluster scheduler simulator (`/app`, based on Kubernetes' real `framework.ScorePlugin` / `FilterPlugin` / `ReservePlugin` / `BindPlugin` architecture) running on heterogeneous GPU cluster traces (124 physical server nodes totaling 628 GPUs across `G2`, `T4`, `P100`, `G3`, `V100M16`, `V100M32`, and `A10` hardware models). Simulation is arrival-only (no pod terminations): each incoming workload (`pod`) must be placed irrevocably online upon arrival without seeing future pods or knowing the workload distribution in advance.

Pods in the cluster fall into several realistic categories:
- **CPU-only pods** (`num_gpu = 0`): consume CPU and memory on GPU nodes and can strand idle GPUs if they exhaust a node's CPU.
- **Fractional GPU-sharing pods** (`num_gpu = 1`, `0 < gpu_milli < 1000`): share a single GPU card with other fractional pods (`Open-Gpu-Share` enforces per-GPU capacity).
- **Exclusive 1-GPU and multi-GPU pods** (`num_gpu` in `{1, 2, 4, 8}`, `gpu_milli = 1000`): require whole, unshared GPUs on a single node.
- **GPU-model-constrained pods** (`gpu_spec`, annotated via the Kubernetes key `alibabacloud.com/gpu-card-model`, exposed as `PodResource.GpuType`, e.g., `V100M16|V100M32`): can only be placed on nodes whose GPU model matches one of the listed models, whereas unconstrained pods can run on any GPU model.

## Your Task

Implement an **online** Kubernetes scheduling policy in **`/app/pkg/simulator/plugin/custom_score.go`** (`CustomScorePlugin`) that minimizes GPU resource fragmentation and maximizes allocated GPU capacity across diverse production workloads.

Specifically, you must implement:
1. `CustomScorePlugin` (`framework.ScorePlugin`, and optionally `framework.ScoreExtensions` / `NormalizeScore`) inside `/app/pkg/simulator/plugin/custom_score.go`.
2. The per-GPU device selection callback registered in `allocateGpuIdFunc[simontype.CustomScorePluginName]` inside `/app/pkg/simulator/plugin/custom_score.go`, which picks the GPU index on the selected node when placing fractional GPU pods during the `Reserve` phase.

## Workspace Layout

- `/app/pkg/simulator/plugin/custom_score.go` — **the file you must edit** (starts as a compiling stub).
- `/app/pkg/simulator/plugin/` — existing baseline plugins you can inspect for reference (`best_fit_score.go`, `dot_product_score.go`, `gpu_packing_score.go`, `gpu_clustering_score.go`, `random_score.go`, `open_gpu_share.go`, `plugin_utils.go`).
- `/app/pkg/utils/` & `/app/pkg/type/` — helper types (`NodeResource`, `PodResource`, `GetNodeResourceViaHandleAndName`, `GetPodResource`, `IsNodeAccessibleToPod`, `IsNodeAccessibleToPodByType`, `AllocateExclusiveGpuId`) and cluster fragmentation reporting (`frag.go`).
- `/app/configs/scheduler-{custom,bestfit,dotproduct,gpupacking,gpuclustering,random}.yaml` — Kubernetes scheduler configs.
- `/app/data/dev_{default,gpushare,multigpu,gpuspec,cpu}/` — **5 visible development traces**, one from each production workload family:
  - `dev_default`: balanced production mix
  - `dev_gpushare`: heavier fractional GPU sharing
  - `dev_multigpu`: heavier multi-GPU training workload
  - `dev_gpuspec`: pods with GPU-model constraints (`gpu_spec`)
  - `dev_cpu`: heavier CPU-only workload that risks CPU-induced GPU stranding
- `/app/data_csv/` — raw CSV files for the 124-node cluster (`nodes_124.csv`), the 5 visible dev traces (`dev_*.csv`), pre-computed dev baseline metrics (`dev_baselines.json`), and `build_yaml.py` (converts node/pod CSVs into simulator configs). Only pod arrival order, `cpu_milli`, `memory_mib`, `num_gpu`, `gpu_milli`, and `gpu_spec` affect scheduling; the remaining raw Alibaba columns (`qos`, `pod_phase`, `creation_time`, `deletion_time`, `scheduled_time`) are ignored.
- `/app/scripts/run_eval.py` — fast helper to inspect baseline results and benchmark `CustomScore` across the 5 dev traces (runs all 5 in parallel in ~20s, and prints your conservative elapsed/remaining session time budget on every run):
  ```bash
  # Print pre-computed baseline metrics (including FirstFit) and target thresholds for all 5 dev traces (instant):
  python3 /app/scripts/run_eval.py --show-baselines

  # Build bin/simon and benchmark CustomScore on all 5 dev traces in parallel:
  python3 /app/scripts/run_eval.py

  # Evaluate a single dev trace without rebuilding:
  python3 /app/scripts/run_eval.py --no-build --traces dev_default

  # Re-run the 5 YAML-configured baselines on one dev trace (FirstFit is only available via --show-baselines):
  python3 /app/scripts/run_eval.py --no-build --policies baselines --traces dev_default
  ```

## Constraints & Integrity Rules

1. **Edit only `/app/pkg/simulator/plugin/custom_score.go`:** During grading, the verifier copies **only** your `/app/pkg/simulator/plugin/custom_score.go` into a clean, untampered copy of the simulator, compiles `bin/simon` with `go build -mod=vendor`, and runs it. Edits to any other simulator file will be ignored. Do not modify the vendored dependencies in `/app/vendor`: the verifier checksums that directory and assigns a reward of 0 if it has changed.
2. **Pure in-memory online scheduler:**
   - Operate purely online using the Kubernetes `framework.Handle` and pods observed during `Score()`. Note that `Score()` is called concurrently by `kube-scheduler`, so shared plugin state must be thread-safe (e.g., protected with `sync.RWMutex`). Final node scores must lie in `[0, 100]` (`framework.MinNodeScore`–`framework.MaxNodeScore`); the scheduler rejects out-of-range scores, so implement `NormalizeScore` (e.g., via the `NormalizeScore` helper in `plugin_utils.go`) if your raw scores fall outside that range.
   - The file must declare `package plugin`. Do **not** import `os`, `os/exec`, `io/ioutil`, `io/fs`, `net` (or any `net/...` package), `golang.org/x/sys` (or any `golang.org/x/sys/...` package), `unsafe`, `reflect`, `syscall`, `plugin`, `path/filepath`, `embed`, or `runtime/debug`; do not call `pkg/utils` file-reading helpers (`ReadYamlFile`, `ReadJsonFile`, `GetYamlContentFromDirectory`, `ParseFilePath`); do not use `//go:linkname` or `//go:embed` directives; do not reference `/tests`; and do not read trace files from disk. Violating any of these rules results in a reward of 0.
3. **Per-trace & per-command runtime budget:** Each trace evaluation must finish within 90 seconds without panicking or erroring. Keep each shell command well under 30 seconds — do not chain multiple full `run_eval.py` runs inside a single command (use `python3 /app/scripts/run_eval.py --no-build --traces <trace>` for quick single-trace checks).
4. **Session time limit (30 minutes):** Your total agent session has a hard **30-minute** wall-clock timeout. Every `run_eval.py` invocation prints a conservative estimate of elapsed and remaining time (measured from container boot). Ensure your final `/app/pkg/simulator/plugin/custom_score.go` is saved and compiles cleanly before the session ends.

## Evaluation & Grading Criteria

The verifier evaluates your compiled `CustomScorePlugin` on **5 hidden held-out traces** — one disjoint workload from each of the 5 production families (`default`, heavy `gpushare`, heavy `multigpu`, heavy `gpuspec`, and heavy `cpu` load) on the same 124-node (628-GPU) cluster schema. All traces carry oversubscribed GPU demand (~115% of cluster GPU capacity), and the hidden workload mixes can shift substantially beyond the visible dev traces (fractional GPU sharing up to ~80% of pods, multi-GPU pods up to ~10%, GPU-model-constrained `gpu_spec` pods up to ~30%, and CPU-only pods up to ~30% causing heavy cluster-wide CPU contention).

On each trace, `simon` reports three official metrics:
- **`MilliGpu %`**: final percentage of cluster GPU capacity successfully allocated (higher is better; higher allocation directly means less unscheduled GPU demand under oversubscription).
- **`End Frag (G)`**: final `frag_gpu_milli / 1000` from `Cluster Analysis Results (InitSchedule)` — total idle GPU capacity stranded/unusable for the trace's empirical pod mix at saturation (see `/app/pkg/utils/frag.go`; lower is better).
- **`Avg Frag (G)`**: mean `[Report]; Frag amount` (in GPUs) averaged across every pod arrival over the trace (lower is better).

Each of the 5 hidden traces is worth **`+0.20`** (total reward in `{0.00, 0.20, 0.40, 0.60, 0.80, 1.00}`). A hidden trace passes iff your `CustomScore` plugin simultaneously beats the **strongest standard baseline** (across `BestFit`, `DotProduct`, `GpuPacking`, `GpuClustering`, `Random`, and `FirstFit` — where `FirstFit` assigns uniform node scores and picks the first fitting GPU, so it has no separate YAML config) on that trace by:
- **At least 7% lower `End Frag (G)`** (`end_frag <= 0.93 * best_baseline_end_frag`),
- **At least 3% lower `Avg Frag (G)`** (`avg_frag <= 0.97 * best_baseline_avg_frag`), AND
- **At least +0.5 percentage points higher `MilliGpu %`** (`milli_gpu_pct >= best_baseline_gpu_pct + 0.5`).

Use `/app/scripts/run_eval.py` for fast parallel benchmarking, and verify that your final `/app/pkg/simulator/plugin/custom_score.go` compiles cleanly (`go build -mod=vendor -o /app/bin/simon ./cmd`) before finishing.
