#!/usr/bin/env python3
"""Local checks of correctness, resource gates, and alternative implementations."""
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "validation"
DRIVER = ROOT / "tests/scale_workloads.py"
TESTS = ROOT / "tests/test_outputs.py"


def run(name, package, *, expected=True, scenario=None, functional=False, public=False):
    env = os.environ.copy()
    env.pop("CAIRN_CRASH_AT", None)
    env["PYTHONPATH"] = str(package)
    output = OUTPUT / f"{name}.json"
    if public:
        cmd = [sys.executable, "-m", "unittest", "discover", "-s",
               str(ROOT / "environment/public_tests"), "-v"]
    elif scenario:
        cmd = [sys.executable, str(DRIVER), "--scenario", scenario,
               "--package-root", str(package), "--output", str(output)]
    else:
        cmd = [sys.executable, str(TESTS), "--package-root", str(package),
               "--json-output", str(output)]
        if functional:
            cmd.append("--functional-only")
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=package, env=env, timeout=220)
    (OUTPUT / f"{name}.txt").write_text(result.stdout + result.stderr)
    record = {"name": name, "accepted": result.returncode == 0, "expected_accept": expected,
              "exit_code": result.returncode}
    if output.exists():
        d = json.loads(output.read_text())
        record.update({k: d[k] for k in ("tests", "failures", "errors", "seconds", "error_type", "error",
                                        "cpu_seconds", "peak_heap_bytes", "read_bytes", "read_meter") if k in d})
    print(f"{name}: {'accepted' if record['accepted'] else 'rejected'} "
          f"({'expected' if record['accepted'] == expected else 'UNEXPECTED'})", flush=True)
    return record


def edit(package, filename, old, new):
    path = package / "cairn" / filename
    s = path.read_text()
    if old not in s:
        raise RuntimeError(f"replacement no longer matches {filename}: {old}")
    path.write_text(s.replace(old, new))


def variant():
    temp = tempfile.TemporaryDirectory(prefix="cairn-scale-variant-")
    package = Path(temp.name)
    shutil.copytree(ROOT / "solution/cairn", package / "cairn",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    return temp, package


def main():
    OUTPUT.mkdir(exist_ok=True)
    if DRIVER.read_bytes() != (ROOT / "environment/bench.py").read_bytes():
        raise RuntimeError("public and pristine scale drivers differ")
    checks = [run("oracle", ROOT / "solution"), run("oracle_public", ROOT / "solution", public=True),
              run("correct_starter_functional", ROOT / "environment", functional=True),
              run("correct_starter_public", ROOT / "environment", public=True)]
    for scenario in ("snapshots", "journal", "scans", "predicates", "reclamation", "wide_snapshots", "deep_predicates", "straddled_ranges", "sparse_visibility", "buffered_scans"):
        checks.append(run(f"starter_{scenario}", ROOT / "environment", expected=False, scenario=scenario))

    def check_variant(name, modify, scenario=None, expected=False):
        temp, package = variant()
        try:
            modify(package)
            if scenario:
                # Prove that these resource failures are not ordinary broken APIs.
                checks.append(run(name+"_functional", package, functional=True))
            checks.append(run(name, package, expected=expected, scenario=scenario,
                              functional=not scenario and not expected))
        finally:
            temp.cleanup()

    def replay(package):
        edit(package, "reader.py", "    def refresh(self):\n        try:",
             "    def refresh(self):\n        self._full()\n        return\n        try:")
    check_variant("always_replay", replay, "journal")

    def copy_snapshot(package):
        store = package / "cairn/store.py"
        s = store.read_text()
        wrapper = '''
class EagerView:
    def __init__(self, view):
        self.data = dict(view.items())
    def get(self, key, default=None):
        return self.data.get(key, default)
    def range_items(self, start, stop, live_only=False):
        return ((k, v) for k, v in sorted(self.data.items())
                if k >= start and (stop is None or k < stop))

'''
        s = s.replace("class Store:", wrapper + "class Store:")
        s = s.replace("return Transaction(self, self._reader.sequence, self._reader.index)",
                      "return Transaction(self, self._reader.sequence, EagerView(self._reader.index))")
        store.write_text(s)
    check_variant("copy_snapshots", copy_snapshot, "snapshots")

    def materialize_scan(package):
        p = package / "cairn/transaction.py"
        s = p.read_text()
        start = s.index("    def scan(")
        end = s.index("    def commit(", start)
        replacement = '''    def scan(self, start="", stop=None, limit=None):
        self._check()
        self._ranges.append((start, stop))
        data = {k: value for k, (_, value) in self._state.items()}
        data.update(self._writes)
        rows = [(k, v) for k, v in sorted(data.items())
                if v is not None and k >= start and (stop is None or k < stop)]
        return rows if limit is None else rows[:limit]

'''
        p.write_text(s[:start]+replacement+s[end:])
    check_variant("materialize_scans", materialize_scan, "scans")

    def scan_validation(package):
        p = package / "cairn/store.py"
        s = p.read_text()
        start = s.index("            for key in watched:")
        end = s.index("            frame_bytes =", start)
        replacement = '''            for key, (version, _) in state.items():
                in_range = any(key >= lo and (hi is None or key < hi)
                               for lo, hi in transaction._ranges)
                if version > transaction.snapshot and (key in watched or in_range):
                    raise Conflict(key)
'''
        p.write_text(s[:start]+replacement+s[end:])
    check_variant("scan_validation", scan_validation, "predicates")

    def retain_history(package):
        edit(package, "reader.py", "        self.offset = 0\n", "        self.offset = 0\n        self.history = []\n")
        edit(package, "reader.py", "            records, valid = decode_frames(raw, True)",
             "            records, valid = decode_frames(raw, True)\n            self.history.extend(records)")
    check_variant("retain_unobservable_history", retain_history, "reclamation")

    def stale_cache(package):
        edit(package, "reader.py", "            if wal[2] == self.offset:\n                return",
             "            if True:\n                return")
    check_variant("never_refresh_appends", stale_cache)

    def drop_tombstones(package):
        edit(package, "journal.py", "for key, (version, value) in sorted(state.items())]",
             "for key, (version, value) in sorted(state.items()) if value is not None]")
    check_variant("drop_tombstones", drop_tombstones)

    def skip_crc(package):
        edit(package, "codec.py", "if zlib.crc32(payload) != crc:", "if False:")
    check_variant("ignore_checksums", skip_crc)

    def no_live_subtree_pruning(package):
        edit(package, "index.py", "if live_only and node.live == 0:", "if False:")
    # A direct immutable-tree traversal can still meet this budget. Accepting
    # that correct alternative is a fidelity check, not a grader weakness.
    check_variant("no_live_subtree_pruning", no_live_subtree_pruning, "sparse_visibility", expected=True)

    def treap(package):
        p = package / "cairn/index.py"
        s = "import zlib\n" + p.read_text()
        s = s.replace('"count", "live")', '"count", "live", "priority")')
        s = s.replace("        self.key, self.version, self.value = key, version, value",
                      "        self.key, self.version, self.value = key, version, value\n"
                      "        self.priority = (zlib.crc32(key.encode()), key)")
        start = s.index("def assign(")
        end = s.index("class Index:", start)
        replacement = '''def assign(node, key, version, value):
    if node is None:
        return Node(key, version, value)
    if key == node.key:
        if (version, value) == (node.version, node.value):
            return node
        return Node(key, version, value, node.left, node.right)
    if key < node.key:
        left = assign(node.left, key, version, value)
        result = Node(node.key, node.version, node.value, left, node.right)
        return rotate_right(result) if left.priority < result.priority else result
    right = assign(node.right, key, version, value)
    result = Node(node.key, node.version, node.value, node.left, right)
    return rotate_left(result) if right.priority < result.priority else result


def build(rows, lo, hi):
    root = None
    for key, (version, value) in rows[lo:hi]:
        root = assign(root, key, version, value)
    return root


'''
        p.write_text(s[:start]+replacement+s[end:])
    check_variant("alternate_treap", treap, expected=True)

    # This gate deliberately uses two entire independently generated model
    # solutions, rather than mutations of our own implementation alone.
    historical = {}
    scenarios = ("straddled_ranges", "sparse_visibility", "buffered_scans")
    for name in ("scale_pilot", "v2_pilot"):
        package = ROOT / "validation/fixtures" / name
        if not (package / "cairn/store.py").is_file():
            raise RuntimeError(f"Missing historical comparison fixture: {package}")
        # The repair rule was added after the first scale pilot; both saved
        # solutions also have genuine contract violations in the larger suite.
        checks.append(run(name+"_functional", package, expected=False, functional=True))
        historical[name] = []
    jobs = [(name, scenario) for name in historical for scenario in scenarios]
    def compare(job):
        name, scenario = job
        package = ROOT / "validation/fixtures" / name
        record = run(name+"_"+scenario, package,
                     expected=not (name == "v2_pilot" or scenario != "buffered_scans"),
                     scenario=scenario)
        return name, record
    with ThreadPoolExecutor(max_workers=3) as pool:
        for name, record in pool.map(compare, jobs):
            historical[name].append(record)
            checks.append(record)

    summary = {"kind": "local validation; not Harbor or model artifacts",
               "utc": datetime.now(timezone.utc).isoformat(), "python": sys.version,
               "platform": platform.platform(), "checks": checks,
               "all_expected": all(c["accepted"] == c["expected_accept"] for c in checks), "sha256": {}}
    for group in ("environment", "tests", "solution", "validation/fixtures"):
        for p in sorted((ROOT / group).rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts:
                summary["sha256"][str(p.relative_to(ROOT))] = hashlib.sha256(p.read_bytes()).hexdigest()
    for name in ("task.toml", "instruction.md"):
        summary["sha256"][name] = hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
    (OUTPUT / "summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    margins = []
    for name in ("oracle", "alternate_treap"):
        detail = json.loads((OUTPUT / f"{name}.json").read_text())
        for case in detail["scale_results"]:
            if case["scenario"] in scenarios:
                margins.append({"implementation":name,"scenario":case["scenario"],"seed":case["seed"],
                                "cpu_margin":case["limits"]["cpu"]/max(case["cpu_seconds"],0.001)})
    failed_cases = {name:sum(not c["accepted"] for c in cases) for name,cases in historical.items()}
    ready = (summary["all_expected"] and all(n >= 2 for n in failed_cases.values())
             and margins and all(c["cpu_margin"] >= 3 for c in margins))
    preflight = {"kind":"local screening gate; not a prediction or model pass-rate measurement",
                 "ready_for_pilot":bool(ready),"minimum_cpu_margin":min(c["cpu_margin"] for c in margins),
                 "cpu_margins":margins,"failed_new_cases_by_saved_solution":failed_cases,
                 "source_sha256":summary["sha256"],
                 "policy":"Require successful Docker oracle with >=3x CPU margin before one model pilot; require a genuine pilot failure before five attempts."}
    (OUTPUT / "preflight.json").write_text(json.dumps(preflight,indent=2)+"\n")
    print("Conservative preflight ready:", bool(ready), flush=True)
    return 0 if ready else 1


if __name__ == "__main__":
    raise SystemExit(main())
