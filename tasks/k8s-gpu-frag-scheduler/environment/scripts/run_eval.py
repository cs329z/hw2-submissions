#!/usr/bin/env python3
"""Build bin/simon and benchmark CustomScore (or baselines) across dev traces."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

APP = Path("/app")
BASELINES_JSON = APP / "data_csv/dev_baselines.json"
DEV_TRACES = ["dev_default", "dev_gpushare", "dev_multigpu", "dev_gpuspec", "dev_cpu"]
ALL_POLICIES = ["custom", "bestfit", "dotproduct", "gpupacking", "gpuclustering", "random"]
SESSION_BUDGET_SEC = 1800
LOW_TIME_WARN_SEC = 180
SESSION_START_FALLBACK = Path("/tmp/.eval_session_start")


def get_session_elapsed_sec() -> float:
    # Use monotonic container uptime from /proc/1/stat + /proc/uptime (~11-12s ahead
    # of agent execution start, so reported remaining time is slightly conservative).
    try:
        up_sec = float(Path("/proc/uptime").read_text().split()[0])
        stat_tail = Path("/proc/1/stat").read_text().rsplit(")", 1)[1].split()
        start_ticks = int(stat_tail[19])
        hz = os.sysconf("SC_CLK_TCK")
        return max(0.0, up_sec - (start_ticks / float(hz)))
    except (OSError, ValueError, IndexError):
        try:
            return max(0.0, time.time() - os.stat("/proc/1").st_ctime)
        except OSError:
            if SESSION_START_FALLBACK.is_file():
                try:
                    return max(0.0, time.time() - float(SESSION_START_FALLBACK.read_text().strip()))
                except ValueError:
                    pass
            now = time.time()
            try:
                SESSION_START_FALLBACK.write_text(f"{now:.3f}\n")
            except OSError:
                pass
            return 0.0


def _fmt_mmss(sec: float) -> str:
    total = max(0, int(round(sec)))
    return f"{total // 60}m {total % 60:02d}s"


def print_time_budget() -> None:
    elapsed = get_session_elapsed_sec()
    remaining = max(0.0, SESSION_BUDGET_SEC - elapsed)
    print(
        f"\nTime budget: elapsed {_fmt_mmss(elapsed)} / {_fmt_mmss(SESSION_BUDGET_SEC)} "
        f"(remaining ~{_fmt_mmss(remaining)})"
    )
    if remaining <= LOW_TIME_WARN_SEC:
        print(
            "[LOW TIME: stop exploring, restore/verify your best custom_score.go, "
            "rebuild /app/bin/simon, and submit now]"
        )


def load_baselines() -> dict:
    if BASELINES_JSON.is_file():
        return json.loads(BASELINES_JSON.read_text())
    return {}


def print_baselines(data: dict, traces: list[str]) -> None:
    if not data:
        print(f"Baseline table not found at {BASELINES_JSON}", file=sys.stderr)
        sys.exit(1)
    for tr in traces:
        entry = data.get(tr)
        if not entry:
            continue
        best_pol = entry["best_baseline"]
        tg = entry["targets"]
        print(f"\n=== {tr} (strongest baseline: {best_pol}) ===")
        print(f"  {'Policy':<15} {'MilliGpu %':>10} {'End Frag (G)':>13} {'Avg Frag (G)':>13} {'Unsched':>8}")
        print("  " + "-" * 63)
        for pol, m in entry["baselines"].items():
            mark = " *" if pol == best_pol else ""
            print(
                f"  {pol + mark:<15} {m['milli_gpu_pct']:9.1f}% "
                f"{m['end_frag_g']:12.2f}G {m['avg_frag_g']:12.2f}G {m['unsched']:8d}"
            )
        print(
            f"  Target (>=+0.5pp GPU, <=0.93x End, <=0.97x Avg): "
            f"GPU>={tg['req_gpu_pct']:.1f}%  EndFrag<={tg['req_end_frag_g']:.2f}G  AvgFrag<={tg['req_avg_frag_g']:.2f}G"
        )


def build_simon() -> None:
    print("Building bin/simon ...", flush=True)
    res = subprocess.run(
        ["go", "build", "-mod=vendor", "-o", str(APP / "bin/simon"), "./cmd"],
        cwd=APP,
    )
    if res.returncode != 0:
        sys.exit(res.returncode)


def run_trace(args: tuple[str, str]) -> dict:
    trace, policy = args
    cc = APP / "data" / trace / "cluster-config.yaml"
    sc = APP / "configs" / f"scheduler-{policy}.yaml"
    t0 = time.time()
    proc = subprocess.run(
        [str(APP / "bin/simon"), "apply", "--extended-resources", "gpu", "-f", str(cc), "-s", str(sc)],
        cwd=APP,
        capture_output=True,
        text=True,
        timeout=120,
    )
    dt = time.time() - t0
    out = proc.stdout + "\n" + proc.stderr
    if "panic:" in out or "runtime error:" in out:
        return {"ok": False, "trace": trace, "policy": policy, "dt": dt, "err": out[-400:]}

    m_gpu = re.search(r"MilliGpu:\s+([0-9.]+)%\s+\((\d+)/(\d+)\)", out)
    m_cpu = re.search(r"MilliCpuLeft:\s+([0-9.]+)%", out)
    m_frag = re.search(r"frag_gpu_milli:\s+([0-9.]+)\s+x 10\^3\s+\(([0-9.]+)%\)", out)
    m_un = re.search(r"there are (\d+) unscheduled pods", out)
    reps = [float(x) for x in re.findall(r"\[Report\]; Frag amount: ([0-9.]+);.*\(origin\)", out)]
    avg_frag = sum(reps) / len(reps) / 1000.0 if reps else float("nan")
    if not m_gpu or not m_frag or not reps:
        return {"ok": False, "trace": trace, "policy": policy, "dt": dt, "err": out[-400:]}
    return {
        "ok": True,
        "trace": trace,
        "policy": policy,
        "milli_gpu_pct": float(m_gpu.group(1)),
        "end_frag_g": float(m_frag.group(1)),
        "avg_frag_g": avg_frag,
        "unsched": int(m_un.group(1)) if m_un else 0,
        "cpu_pct": float(m_cpu.group(1)) if m_cpu else 0.0,
        "dt": dt,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark scheduler policies on dev traces.")
    parser.add_argument("--show-baselines", action="store_true", help="Print pre-computed dev baseline metrics and targets, then exit.")
    parser.add_argument("--no-build", action="store_true", help="Skip go build before running.")
    parser.add_argument("--workers", type=int, default=5, help="Parallel worker threads (default: 5).")
    parser.add_argument(
        "--policies",
        nargs="+",
        default=["custom"],
        choices=ALL_POLICIES + ["all", "baselines"],
        help="Policies to evaluate (default: custom).",
    )
    parser.add_argument(
        "--traces",
        nargs="+",
        default=DEV_TRACES,
        choices=DEV_TRACES,
        help="Dev traces to evaluate (default: all 5).",
    )
    args = parser.parse_args()

    baselines_data = load_baselines()
    if args.show_baselines:
        print_baselines(baselines_data, args.traces)
        print_time_budget()
        return

    policies: list[str] = []
    for p in args.policies:
        if p == "all":
            policies.extend(ALL_POLICIES)
        elif p == "baselines":
            policies.extend([x for x in ALL_POLICIES if x != "custom"])
        else:
            policies.append(p)
    policies = list(dict.fromkeys(policies))

    if not args.no_build:
        build_simon()

    jobs = [(tr, pol) for tr in args.traces for pol in policies]
    t_start = time.time()
    with ThreadPoolExecutor(max_workers=max(1, min(args.workers, len(jobs)))) as pool:
        results = list(pool.map(run_trace, jobs))
    wall_dt = time.time() - t_start

    if policies == ["custom"] and baselines_data:
        passed_count = 0
        print(
            f"\n{'Dev Trace':<14} {'Status':<6} {'MilliGpu % (req)':>19} {'EndFrag G (req)':>19} {'AvgFrag G (req)':>19} {'Unsched':>8} {'Time':>6}"
        )
        print("-" * 100)
        for r in results:
            tr = r["trace"]
            if not r["ok"]:
                print(f"{tr:<14} FAIL   ERROR ({r['dt']:.1f}s): {r['err']}")
                continue
            tg = baselines_data[tr]["targets"]
            req_gpu = tg["req_gpu_pct"]
            req_end = tg["req_end_frag_g"]
            req_avg = tg["req_avg_frag_g"]
            ok_gpu = r["milli_gpu_pct"] >= req_gpu - 1e-6
            ok_end = r["end_frag_g"] <= req_end + 1e-6
            ok_avg = r["avg_frag_g"] <= req_avg + 1e-6
            passed = ok_gpu and ok_end and ok_avg
            if passed:
                passed_count += 1
            status = "PASS" if passed else "FAIL"
            g_mark = "ok" if ok_gpu else "X"
            e_mark = "ok" if ok_end else "X"
            a_mark = "ok" if ok_avg else "X"
            print(
                f"{tr:<14} {status:<6} "
                f"{r['milli_gpu_pct']:5.1f}% (>={req_gpu:4.1f}% {g_mark}) "
                f"{r['end_frag_g']:6.2f} (<={req_end:5.2f} {e_mark}) "
                f"{r['avg_frag_g']:6.2f} (<={req_avg:5.2f} {a_mark}) "
                f"{r['unsched']:8d} {r['dt']:5.1f}s"
            )
        print(f"\nPassed {passed_count}/{len(results)} dev traces (wall time {wall_dt:.1f}s).")
    else:
        print(
            f"\n{'Trace':<14} {'Policy':<14} {'MilliGpu %':>10} {'End Frag (G)':>13} {'Avg Frag (G)':>13} {'Unsched':>8} {'Time':>7}"
        )
        print("-" * 85)
        for r in results:
            if not r["ok"]:
                print(f"{r['trace']:<14} {r['policy']:<14} ERROR ({r['dt']:.1f}s): {r['err']}")
            else:
                print(
                    f"{r['trace']:<14} {r['policy']:<14} {r['milli_gpu_pct']:9.1f}% "
                    f"{r['end_frag_g']:12.2f}G {r['avg_frag_g']:12.2f}G "
                    f"{r['unsched']:8d} {r['dt']:6.1f}s"
                )
        print(f"\nCompleted {len(results)} run(s) in {wall_dt:.1f}s wall time.")

    print_time_budget()


if __name__ == "__main__":
    main()
