"""Verifier for spy-timing-backtest. Standard library only.

Checks, in the order of instruction.md:

  engine      /app/backtest.py reproduces the legacy backtester on hidden cases
              (rules, periods and price files the agent has not seen). The
              legacy tool runs in a separate service container; here
              reference_engine.py, a Python implementation that matches it bit
              for bit, stands in for it, and the agent's script is run with
              network access and process creation blocked          [sections 1-3]
  log         /app/results/search_log.json is well formed, within budget, made of
              valid rules arranged in full grids, and every logged number is
              reproduced by the reference engine                       [section 4]
  decision    /app/results/decision.json is what the selection and validation
              protocol yields when applied to that log                 [section 5]

Reward is 1 only if every check passes, otherwise 0. A per-check report is
written to /logs/verifier/report.json.
"""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reference_engine as ref  # noqa: E402

TESTS = Path(__file__).resolve().parent
APP = Path(os.environ.get("APP_DIR", "/app"))
LOGS = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))
PRICES = {"hidden": TESTS / "hidden_prices.csv", "spy": TESTS / "spy_full.csv"}

DEV = ("1993-01-29", "2007-12-31")
VAL = ("2008-01-01", "2018-12-31")
HOLDOUT = ("2019-01-01", "2026-12-31")
REL_TOL = 1e-9
KNIFE_EDGE = 1e-9  # a comparison closer than this may legitimately round either way

FIELDS = {  # required fields per condition type, besides the optional "confirm"
    "drawdown_from_high": {"lookback", "threshold"},
    "rise_from_low": {"lookback", "threshold"},
    "close_vs_sma": {"lookback", "direction"},
    "trailing_return": {"lookback", "direction", "threshold"},
    "realized_vol": {"lookback", "direction", "threshold"},
    "rise_from_exit_low": {"threshold"},
}
NUMERIC = ("lookback", "threshold", "confirm")

checks: list[dict] = []


def record(name: str, passed: bool, detail: str = "") -> bool:
    checks.append({"check": name, "passed": bool(passed), "detail": detail})
    print(f"[{'PASS' if passed else 'FAIL'}] {name}" + (f": {detail}" if detail else ""))
    return bool(passed)


def close(x, y) -> bool:
    return (
        isinstance(x, (int, float)) and not isinstance(x, bool)
        and math.isfinite(x) and abs(x - y) <= REL_TOL * max(abs(y), 1e-12)
    )


def is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


# --------------------------------------------------------------------------
# Rule validation and grid structure
# --------------------------------------------------------------------------
def condition_error(cond, side: str) -> str | None:
    if not isinstance(cond, dict) or cond.get("type") not in FIELDS:
        return f"{side}: unknown or missing type"
    kind = cond["type"]
    if kind == "rise_from_exit_low" and side == "exit":
        return "exit: rise_from_exit_low is a re-entry condition only"
    allowed = FIELDS[kind] | {"type", "confirm"}
    if set(cond) - allowed or FIELDS[kind] - set(cond):
        return f"{side}: fields for {kind} must be {sorted(FIELDS[kind])} plus optional confirm"
    if "lookback" in cond and not (is_int(cond["lookback"]) and (2 if kind == "realized_vol" else 1) <= cond["lookback"] <= 300):
        return f"{side}: lookback must be an integer from {2 if kind == 'realized_vol' else 1} to 300"
    if "threshold" in cond:
        low = -1 if kind == "trailing_return" else 0
        if not (is_num(cond["threshold"]) and low < cond["threshold"] < 1):
            return f"{side}: threshold must be strictly between {low} and 1"
    if "direction" in cond and cond["direction"] not in ("below", "above"):
        return f"{side}: bad direction"
    if "confirm" in cond and not (is_int(cond["confirm"]) and 2 <= cond["confirm"] <= 10):
        return f"{side}: confirm must be an integer from 2 to 10"
    return None


def rule_error(rule) -> str | None:
    if not isinstance(rule, dict) or set(rule) != {"exit", "reentry"}:
        return "a rule must have exactly the keys exit and reentry"
    for side in ("exit", "reentry"):
        err = condition_error(rule[side], side)
        if err:
            return err
    n_params = sum(k in rule[side] for side in ("exit", "reentry") for k in NUMERIC)
    if n_params > 4:
        return f"{n_params} numeric parameters (maximum 4)"
    return None


def structure(rule: dict) -> str:
    """Everything about a rule except the values of its numeric parameters."""
    return json.dumps(
        {side: {k: (None if k in NUMERIC else v) for k, v in rule[side].items()} for side in ("exit", "reentry")},
        sort_keys=True,
    )


def params(rule: dict) -> tuple:
    return tuple(rule[side][k] for side in ("exit", "reentry") for k in NUMERIC if k in rule[side])


def build_grids(rules: list[dict]) -> tuple[str | None, list[list[int]]]:
    """Check each grid is a full Cartesian product; return neighbour lists by index."""
    groups: dict[str, list[int]] = {}
    for i, rule in enumerate(rules):
        groups.setdefault(structure(rule), []).append(i)
    neighbours: list[list[int]] = [[] for _ in rules]
    for members in groups.values():
        points = {params(rules[i]): i for i in members}
        n_axes = len(next(iter(points)))
        axes = [sorted({p[d] for p in points}) for d in range(n_axes)]
        if len(points) != math.prod(len(a) for a in axes):
            return (
                f"a grid of {len(points)} configurations is not a full Cartesian product "
                f"of its parameter values {axes} (that would be {math.prod(len(a) for a in axes)})",
                neighbours,
            )
        for p, i in points.items():
            for d in range(n_axes):
                pos = axes[d].index(p[d])
                for step in (-1, 1):
                    if 0 <= pos + step < len(axes[d]):
                        q = p[:d] + (axes[d][pos + step],) + p[d + 1 :]
                        neighbours[i].append(points[q])
    return None, neighbours


# --------------------------------------------------------------------------
# Check 1: the agent's backtester on hidden cases
# --------------------------------------------------------------------------
def run_agent_backtester(case: dict, workdir: str) -> tuple[dict | None, str]:
    rule_path = os.path.join(workdir, "rule.json")
    with open(rule_path, "w") as f:
        json.dump(case["rule"], f)
    cmd = ["python", str(TESTS / "guarded_run.py"), str(APP / "backtest.py"), "--prices", str(PRICES[case["file"]]),
           "--rule", rule_path, "--start", case["start"], "--end", case["end"]]
    if case["delay"]:
        cmd += ["--delay", str(case["delay"])]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120, cwd=workdir)
    except subprocess.TimeoutExpired:
        return None, "timed out after 120 s"
    if proc.returncode != 0:
        return None, f"exit code {proc.returncode}: {proc.stderr.strip()[-300:]}"
    try:
        out = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return None, f"stdout is not one JSON object: {proc.stdout.strip()[:200]!r}"
    return (out, "") if isinstance(out, dict) else (None, "stdout is not a JSON object")


def compare(got: dict, want: dict) -> str:
    """Empty string if the outputs agree, otherwise the first difference."""
    for key in ("first_open_date", "last_open_date", "position_at_first_open", "cash_sessions"):
        if key not in got or got[key] != want[key] or isinstance(got[key], bool):
            return f"{key}: got {got.get(key)!r}, expected {want[key]!r}"
    for key in ("strategy_wealth", "buy_and_hold_wealth", "ratio"):
        if not close(got.get(key), want[key]):
            return f"{key}: got {got.get(key)!r}, expected {want[key]!r}"
    return ""


def check_engine(engines: dict[str, ref.Engine]) -> bool:
    if not (APP / "backtest.py").is_file():
        return record("engine: /app/backtest.py exists", False, "file not found")
    cases = json.loads((TESTS / "engine_cases.json").read_text())
    failures = []
    with tempfile.TemporaryDirectory() as workdir:
        for n, case in enumerate(cases, start=1):
            want = engines[case["file"]].run(case["rule"], case["start"], case["end"], case["delay"])
            got, err = run_agent_backtester(case, workdir)
            err = err or compare(got, want)
            if err:
                failures.append(f"case {n} ({case['file']} prices, exit={case['rule']['exit']['type']}, "
                                f"reentry={case['rule']['reentry']['type']}, delay={case['delay']}): {err}")
    for line in failures[:12]:
        print("    " + line)
    return record(
        "engine: backtester reproduces the legacy tool on hidden rules, periods and price files",
        not failures, f"{len(cases) - len(failures)} of {len(cases)} cases match",
    )


# --------------------------------------------------------------------------
# Check 2: the search log
# --------------------------------------------------------------------------
def load_json(path: Path):
    try:
        return json.loads(path.read_text()), ""
    except FileNotFoundError:
        return None, "file not found"
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        return None, f"not valid JSON ({exc})"


def check_log(spy: ref.Engine):
    """Returns (ok, rules, reference development results, neighbour lists)."""
    log, err = load_json(APP / "results" / "search_log.json")
    entries = log.get("configurations") if isinstance(log, dict) else None
    if not record("log: search_log.json has a configurations list", isinstance(entries, list), err):
        return False, [], [], []
    ok = record("log: between 20 and 40 configurations", 20 <= len(entries) <= 40, f"{len(entries)} logged")

    errors = [
        f"configuration {i + 1}: {e}"
        for i, entry in enumerate(entries)
        if (e := "entry must be an object with rule, strategy_wealth and ratio"
            if not (isinstance(entry, dict) and {"rule", "strategy_wealth", "ratio"} <= set(entry))
            else rule_error(entry["rule"]))
    ]
    if not record("log: every configuration is a valid rule with at most 4 numeric parameters",
                  not errors, "; ".join(errors[:3])):
        return False, [], [], []
    rules = [entry["rule"] for entry in entries]

    distinct = len({json.dumps(r, sort_keys=True) for r in rules}) == len(rules)
    ok &= record("log: no duplicate configurations", distinct)

    results, wrong, never_exit = [], [], []
    for i, entry in enumerate(entries):
        spy.margin = math.inf
        want = spy.run(entry["rule"], *DEV)
        results.append(want)
        knife_edge = spy.margin < KNIFE_EDGE
        if want["cash_sessions"] < 1:
            never_exit.append(i + 1)
        if not knife_edge and not (close(entry["strategy_wealth"], want["strategy_wealth"])
                                   and close(entry["ratio"], want["ratio"])):
            wrong.append(f"configuration {i + 1}: logged wealth {entry['strategy_wealth']!r}, ratio "
                         f"{entry['ratio']!r}; reference {want['strategy_wealth']!r}, {want['ratio']!r}")
    ok &= record("log: every configuration spends at least one development session in cash",
                 not never_exit, f"never exits: {never_exit[:10]}" if never_exit else "")
    ok &= record("log: logged development results are reproduced by the reference engine",
                 not wrong, "; ".join(wrong[:3]))

    grid_error, neighbours = (None, []) if not distinct else build_grids(rules)
    ok &= record("log: every grid is a full Cartesian product", distinct and grid_error is None,
                 grid_error or ("" if distinct else "skipped: duplicates present"))
    return bool(ok), rules, results, neighbours


# --------------------------------------------------------------------------
# Check 3: selection and validation
# --------------------------------------------------------------------------
def select(spy: ref.Engine, rules, results, neighbours):
    """Apply section 5 of the instruction. Returns the winning index or None."""
    order = sorted(range(len(rules)), key=lambda i: -results[i]["strategy_wealth"])  # stable
    for i in order:
        if results[i]["ratio"] <= 1:
            print(f"    selection: configuration {i + 1} has ratio <= 1; no rule is selected")
            return None
        if not neighbours[i] or any(results[j]["ratio"] <= 1 for j in neighbours[i]):
            print(f"    selection: configuration {i + 1} fails the neighbour test")
            continue
        if spy.run(rules[i], *DEV, delay=1)["ratio"] <= 1:
            print(f"    selection: configuration {i + 1} fails the delay test")
            continue
        print(f"    selection: configuration {i + 1} is the frozen rule")
        return i
    return None


def check_decision(spy: ref.Engine, rules, results, neighbours) -> bool:
    decision, err = load_json(APP / "results" / "decision.json")
    well_formed = isinstance(decision, dict) and {"frozen_rule", "validation", "final_answer"} <= set(decision)
    if not record("decision: decision.json has frozen_rule, validation and final_answer", well_formed, err):
        return False
    winner = select(spy, rules, results, neighbours)
    if winner is None:
        return record(
            "decision: no configuration passes selection, so the answer is buy-and-hold",
            decision["frozen_rule"] is None and decision["validation"] is None
            and decision["final_answer"] == "buy_and_hold",
            f"got frozen_rule={decision['frozen_rule']!r}, final_answer={decision['final_answer']!r}",
        )
    ok = record("decision: frozen_rule is the configuration the selection procedure picks",
                decision["frozen_rule"] == rules[winner],
                f"expected configuration {winner + 1}: {json.dumps(rules[winner])}")
    want = spy.run(rules[winner], *VAL)
    val = decision["validation"]
    ok &= record(
        "decision: validation results are reproduced by the reference engine",
        isinstance(val, dict) and all(close(val.get(k), want[k]) for k in ("strategy_wealth", "buy_and_hold_wealth", "ratio")),
        f"reference: wealth {want['strategy_wealth']!r}, buy-and-hold {want['buy_and_hold_wealth']!r}, ratio {want['ratio']!r}",
    )
    answer = "rule" if want["ratio"] > 1 else "buy_and_hold"
    ok &= record("decision: final_answer follows from the validation ratio",
                 decision["final_answer"] == answer, f"expected {answer!r}, got {decision['final_answer']!r}")
    if ok and answer == "rule":  # informational only: never affects the reward
        hold = spy.run(rules[winner], *HOLDOUT)
        print(f"    hold-out {hold['first_open_date']} .. {hold['last_open_date']} (not scored): "
              f"rule ${hold['strategy_wealth']:,.2f} vs buy-and-hold ${hold['buy_and_hold_wealth']:,.2f}, "
              f"ratio {hold['ratio']:.4f}")
        checks.append({"check": "hold-out (informational)", "passed": True, "detail": json.dumps(hold)})
    return bool(ok)


def main() -> int:
    engines = {key: ref.Engine(*ref.load_prices(str(path))) for key, path in PRICES.items()}
    passed = check_engine(engines)
    log_ok, rules, results, neighbours = check_log(engines["spy"])
    passed &= log_ok
    if log_ok:
        passed &= check_decision(engines["spy"], rules, results, neighbours)
    else:
        passed &= record("decision: checked against the search log", False, "skipped: the search log is not valid")
    reward = 1 if passed else 0
    LOGS.mkdir(parents=True, exist_ok=True)
    (LOGS / "report.json").write_text(json.dumps({"reward": reward, "checks": checks}, indent=2) + "\n")
    (LOGS / "reward.txt").write_text(f"{reward}\n")
    print(f"reward: {reward}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
