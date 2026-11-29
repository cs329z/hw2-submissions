"""Conformance suite for the Harbor Exchange core (Rulebook v5.0).

Drives only the public interface `harborx.Exchange(config).process(command)` and compares
the returned events with the outcome the rulebook prescribes:

  1. rule scenarios  - short hand-derived sequences, one rule (or rule interaction) each;
  2. command logs    - long randomized sessions with every returned event list checked; at a
                       few points per log the venue is replaced by one restored from its own
                       snapshot (rule 19), which must not change anything.

  0. independence   - harborx must be source code of its own: the legacy core is removed before
                       harborx is imported and an audit hook refuses to run legacy bytecode;
  3. bench sessions  - two long deep-book sessions (rule 20): the events must be identical to
                       those of the certified reference implementation (shipped with this
                       suite as ref_harborx) and the time spent must not exceed twelve times
                       the reference's time on this machine plus five seconds.

Events are compared as JSON values (so tuples vs lists do not matter). Exit status 0 only
if every scenario, every log and both bench sessions pass. A breakdown is printed and
written to /logs/verifier/details.json.

usage: test_outputs.py [--app DIR] [--details FILE] [--no-bench]     (maintainer options)
"""
import copy
import gzip
import importlib.util
import json
import os
import shutil
import signal
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))


def _option(flag, default):
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else default


APP = _option("--app", "/app")
DETAILS = _option("--details", "/logs/verifier/details.json")
RUN_BENCH = "--no-bench" not in sys.argv
BENCH_FACTOR = 12.0        # rule 20.2
BENCH_ALLOWANCE = 5.0      # seconds
STEP_SECONDS = 20          # per scenario / per log
LOGS_BUDGET = 400          # seconds for all scenarios and logs together
RESTORE = "$restore"       # pseudo-command: replace the venue by one restored from its own snapshot


class Timeout(Exception):
    pass


def _alarm(signum, frame):
    raise Timeout("time limit exceeded")


# --------------------------------------------------------------------------- independence guard
# harborx must be its own implementation: plain Python source that does not run the legacy core.
# Before harborx is imported the legacy core is deleted, cached bytecode under /app/harborx is
# removed, and an audit hook refuses to load bytecode that has no source, to deserialize code
# outside the import system, to run legacy code objects, or to start other programs.
BLOCKED_EVENTS = ("subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "os.spawn", "os.fork",
                  "os.forkpty", "ctypes.dlopen", "pty.spawn")


class Refused(Exception):
    pass


def _importing_from_source():
    """True if the bytecode being deserialized is a cache of a source file, read by the import system."""
    caller = sys._getframe(2)               # 0: this function, 1: _guard, 2: whoever called marshal
    if not caller.f_code.co_filename.startswith("<frozen importlib"):
        return False
    frame = caller
    while frame is not None:
        if getattr(frame.f_code, "co_qualname", frame.f_code.co_name).startswith("SourcelessFileLoader"):
            return False
        frame = frame.f_back
    return True


def _guard(event, args):
    if event in BLOCKED_EVENTS:
        raise Refused("harborx may not start other programs (%s)" % event)
    if event in ("marshal.loads", "marshal.load") and not _importing_from_source():
        raise Refused("harborx may not load bytecode without source (%s)" % event)
    if event == "exec" and args and str(getattr(args[0], "co_filename", "")).startswith("<legacy_core>"):
        raise Refused("harborx may not run code of the legacy core")


def isolate(app):
    """Remove the legacy core and stale bytecode, check harborx is source only, install the guard."""
    legacy = os.path.join(app, "legacy_core")
    if os.path.isdir(legacy):
        shutil.rmtree(legacy)
    package = os.path.join(app, "harborx")
    problems = []
    for folder, dirs, files in os.walk(package):
        if "__pycache__" in dirs:
            shutil.rmtree(os.path.join(folder, "__pycache__"))
            dirs.remove("__pycache__")
        for name in files:
            if not name.endswith((".py", ".md", ".txt", ".json")):
                problems.append(os.path.relpath(os.path.join(folder, name), app))
    sys.dont_write_bytecode = True
    sys.addaudithook(_guard)
    return problems


def load_scenarios():
    spec = importlib.util.spec_from_file_location("_conformance_scenarios", os.path.join(HERE, "scenarios.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.SCENARIOS


def load_logs():
    with gzip.open(os.path.join(HERE, "fuzz_cases.json.gz"), "rt", encoding="utf-8") as handle:
        return json.load(handle)


def jsonable(value):
    return json.loads(json.dumps(value))


def replay(exchange_cls, config, steps):
    """steps: iterable of (command, expected-or-None). Returns None if all checked steps match,
    else a dict describing the first mismatch."""
    signal.alarm(STEP_SECONDS)
    try:
        venue = exchange_cls(copy.deepcopy(config))
        for index, (command, expected) in enumerate(steps):
            if command["type"] == RESTORE:          # fail-over (rule 19): snapshot -> JSON -> restored venue
                venue = exchange_cls.restore(copy.deepcopy(config), jsonable(venue.snapshot()))
                continue
            got = jsonable(venue.process(copy.deepcopy(command)))
            if expected is not None and got != expected:
                return {"step": index, "command": command, "expected": expected, "got": got}
        return None
    except BaseException as exc:                                # noqa: BLE001 - anything the engine throws is a failure
        if isinstance(exc, KeyboardInterrupt):
            raise
        return {"step": locals().get("index", -1), "command": locals().get("command"),
                "error": "%s: %s" % (type(exc).__name__, exc),
                "trace": traceback.format_exc(limit=4)}
    finally:
        signal.alarm(0)


def load_bench():
    folder = os.path.join(HERE, "bench")
    with open(os.path.join(folder, "config.json"), encoding="utf-8") as handle:
        config = json.load(handle)
    sessions = []
    for name in sorted(os.listdir(folder)):
        if name.endswith(".jsonl.gz"):
            with gzip.open(os.path.join(folder, name), "rt", encoding="utf-8") as handle:
                sessions.append((name[:-len(".jsonl.gz")], [json.loads(line) for line in handle]))
    return config, sessions


def timed_run(exchange_cls, config, commands, stop_after=None):
    """Replay a bench session. Returns (seconds spent in process(), outputs)."""
    fresh = [dict(command) for command in commands]
    venue = exchange_cls(copy.deepcopy(config))
    out = []
    if stop_after:
        signal.setitimer(signal.ITIMER_REAL, stop_after)
    try:
        start = time.perf_counter()
        for command in fresh:
            out.append(venue.process(command))
        return time.perf_counter() - start, out
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


def bench(exchange_cls):
    """Rule 20: same events as the certified reference, within BENCH_FACTOR x its time + allowance."""
    from ref_harborx import Exchange as Reference
    config, sessions = load_bench()
    results = []
    for name, commands in sessions:
        ref_seconds, expected = timed_run(Reference, config, commands)
        ref_seconds = min(ref_seconds, timed_run(Reference, config, commands)[0])
        limit = BENCH_FACTOR * ref_seconds + BENCH_ALLOWANCE
        result = {"session": name, "reference_seconds": round(ref_seconds, 2), "limit_seconds": round(limit, 2),
                  "seconds": None, "events_ok": False, "speed_ok": False, "note": ""}
        results.append(result)
        try:
            seconds, got = timed_run(exchange_cls, config, commands, stop_after=1.5 * limit + 5)
            if seconds > limit:                         # one more chance against a noisy machine
                seconds = min(seconds, timed_run(exchange_cls, config, commands, stop_after=1.5 * limit + 5)[0])
        except Timeout:
            result["note"] = "stopped: more than one and a half times the time limit"
            continue
        except BaseException as exc:                    # noqa: BLE001
            if isinstance(exc, KeyboardInterrupt):
                raise
            result["note"] = "engine raised %s: %s" % (type(exc).__name__, exc)
            continue
        result["seconds"] = round(seconds, 2)
        result["speed_ok"] = seconds <= limit
        try:
            got = jsonable(got)
        except (TypeError, ValueError) as exc:
            result["note"] = "events are not JSON values: %s" % exc
            continue
        expected = jsonable(expected)
        if got == expected:
            result["events_ok"] = True
        else:
            index = next(i for i, (a, b) in enumerate(zip(got, expected)) if a != b)
            result["note"] = "first differing event list at command %d: %s" % (index, json.dumps(commands[index]))
    return results


def brief(mismatch):
    if "error" in mismatch:
        return "step %s: engine raised %s" % (mismatch["step"], mismatch["error"])
    return "step %s %s\n          expected %s\n          got      %s" % (
        mismatch["step"], json.dumps(mismatch["command"]), json.dumps(mismatch["expected"]),
        json.dumps(mismatch["got"]))


def main():
    signal.signal(signal.SIGALRM, _alarm)
    details = {"import_error": None, "scenarios": [], "logs_failed": [], "logs_total": 0, "bench": []}
    scenarios = load_scenarios()
    logs = load_logs()

    problems = isolate(APP)
    if problems:
        details["import_error"] = "harborx must consist of Python source files only: %s" % ", ".join(problems[:5])
        print("FAIL  " + details["import_error"])
        write_details(details)
        return 1
    import ref_harborx                      # noqa: F401  - the certified reference is loaded before the guard matters
    sys.path.append(APP)                    # appended: nothing in /app can shadow the suite or the stdlib
    try:
        signal.alarm(STEP_SECONDS)
        from harborx import Exchange
        signal.alarm(0)
    except BaseException as exc:            # noqa: BLE001
        signal.alarm(0)
        details["import_error"] = "%s: %s" % (type(exc).__name__, exc)
        print("FAIL  cannot import harborx.Exchange from %s: %s" % (APP, details["import_error"]))
        write_details(details)
        return 1

    print("== rule scenarios")
    failed_scenarios = 0
    for scenario in scenarios:
        mismatch = replay(Exchange, scenario["config"], scenario["steps"])
        details["scenarios"].append({"name": scenario["name"], "rule": scenario["rule"],
                                     "passed": mismatch is None, "mismatch": mismatch})
        if mismatch is None:
            print("PASS  %-10s %s" % (scenario["rule"], scenario["name"]))
        else:
            failed_scenarios += 1
            print("FAIL  %-10s %s\n        %s" % (scenario["rule"], scenario["name"], brief(mismatch)))

    failed_logs = 0
    first = None
    started = time.time()
    for log in logs["logs"]:
        config = logs["configs"][log["config"]]
        if time.time() - started > LOGS_BUDGET:
            mismatch = {"step": -1, "command": None, "error": "time budget of the suite exhausted"}
        else:
            mismatch = replay(Exchange, config, zip(log["commands"], log["expected"]))
        if mismatch is not None:
            failed_logs += 1
            details["logs_failed"].append({"seed": log["seed"], "mismatch": mismatch})
            if first is None:
                first = (log["seed"], mismatch)
    details["logs_total"] = len(logs["logs"])
    print("\n== random command logs: %d/%d match the rulebook" % (len(logs["logs"]) - failed_logs, len(logs["logs"])))
    if first is not None:
        print("first failing log (seed %s):\n        %s" % (first[0], brief(first[1])))

    failed_bench = 0
    if RUN_BENCH:
        print("\n== bench sessions (events identical to the reference; time <= %gx reference + %gs)" % (
            BENCH_FACTOR, BENCH_ALLOWANCE))
        details["bench"] = bench(Exchange)
        for result in details["bench"]:
            ok = result["events_ok"] and result["speed_ok"]
            failed_bench += not ok
            timing = "no time" if result["seconds"] is None else "%.2fs (%.1fx)" % (
                result["seconds"], result["seconds"] / max(result["reference_seconds"], 1e-9))
            print("%s  %-10s reference %.2fs, limit %.2fs, engine %s, events %s%s" % (
                "PASS" if ok else "FAIL", result["session"], result["reference_seconds"], result["limit_seconds"],
                timing, "identical" if result["events_ok"] else "DIFFERENT",
                "" if not result["note"] else "\n        " + result["note"]))

    print("\nscenarios passed: %d/%d; command logs passed: %d/%d; bench sessions passed: %s" % (
        len(scenarios) - failed_scenarios, len(scenarios), len(logs["logs"]) - failed_logs, len(logs["logs"]),
        "%d/%d" % (len(details["bench"]) - failed_bench, len(details["bench"])) if RUN_BENCH else "skipped"))
    write_details(details)
    return 0 if failed_scenarios == 0 and failed_logs == 0 and failed_bench == 0 else 1


def write_details(details):
    try:
        os.makedirs(os.path.dirname(DETAILS), exist_ok=True)
        # keep the file small: only the first 25 failing logs in full
        details = dict(details, logs_failed_count=len(details["logs_failed"]), logs_failed=details["logs_failed"][:25])
        with open(DETAILS, "w", encoding="utf-8") as handle:
            json.dump(details, handle, indent=1)
    except OSError as exc:
        print("could not write details:", exc)


if __name__ == "__main__":
    sys.exit(main())
