"""Check that the verifier rewards exactly what SPEC.md asks for.

Run from the repository root (no Docker needed):

    uv run python tasks/ledger-reconcile/dev/check_variants.py

For each variant of /app (the starting code, the oracle, the oracle minus one
fix, plausible wrong fixes, and an independent rewrite), this copies the app,
applies the change, and runs the verifier's own check on the March sample and
on every held-out export. It prints the reward each variant would get and fails
if any expectation below is violated.
"""

import importlib.util
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
APP = TASK / "environment" / "app"
SAMPLE = APP / "data" / "2026-03"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


verifier = load("verifier", TASK / "tests" / "test_outputs.py")
fixes = load("fixes", TASK / "solution" / "fixes.py")
ALL = list(fixes.FIXES)
# Bugs whose effect shows up in the March sample. The others don't.
REVEALED_BY_SAMPLE = {"livemode", "fx", "refund_rate"}

WRONG_FIXES = {
    # Tracks refunded totals in export order instead of using previous_attributes:
    # wrong for out-of-order events and for charges refunded in an earlier export.
    "refund_delta": (
        "refund delta from a running total",
        [
            ("ledger/report.py", "    months = {}\n",
             "    months = {}\n    refunded_so_far = {}\n"),
            ("ledger/report.py", '            refunded = obj["amount_refunded"]\n',
             '            refunded = obj["amount_refunded"] - refunded_so_far.get(obj["id"], 0)\n'
             '            refunded_so_far[obj["id"]] = obj["amount_refunded"]\n'),
        ],
    ),
    # Handles yen but treats every other currency as two-decimal: the starting
    # code's approach, with an explicit table that forgets KWD.
    "exponent": (
        "exponent table without KWD",
        [
            ("ledger/money.py",
             '    if currency == "jpy":  # yen has no minor unit\n'
             "        return Decimal(amount)\n"
             "    return Decimal(amount) / 100\n",
             '    return Decimal(amount).scaleb(-{"jpy": 0}.get(currency, 2))\n'),
        ],
    ),
    # Steps back over weekends only, so holidays still pick up the next day's rate.
    "fx": (
        "fx skips weekends only",
        [
            ("ledger/fx.py", "import bisect\n", "import bisect\nfrom datetime import timedelta\n"),
            ("ledger/fx.py", "        i = bisect.bisect_left(dates, on_date)\n",
             "        while on_date.weekday() >= 5:\n"
             "            on_date -= timedelta(days=1)\n"
             "        i = bisect.bisect_left(dates, on_date)\n"),
        ],
    ),
    # Rounds once per month instead of once per event.
    "rounding": (
        "exact sums, rounded half up per month",
        [
            ("ledger/money.py", "from decimal import Decimal\n",
             "from decimal import ROUND_HALF_UP, Decimal\n"),
            ("ledger/money.py", "    return usd.quantize(CENT)\n", "    return usd\n"),
            ("ledger/report.py", '    return f"{value:.2f}"\n',
             '    from decimal import ROUND_HALF_UP, Decimal\n'
             '    return f"{Decimal(value).quantize(Decimal(\'0.01\'), rounding=ROUND_HALF_UP):.2f}"\n'),
        ],
    ),
    # Handles reinstatement events but adds them to disputes like withdrawals.
    "reinstated": (
        "reinstatements added instead of subtracted",
        [
            ("ledger/events.py", '    "charge.dispute.funds_withdrawn",\n}\n',
             '    "charge.dispute.funds_withdrawn",\n    "charge.dispute.funds_reinstated",\n}\n'),
            ("ledger/report.py", '        elif kind == "charge.dispute.funds_withdrawn":\n',
             '        elif kind in ("charge.dispute.funds_withdrawn", "charge.dispute.funds_reinstated"):\n'),
        ],
    ),
}

REWRITE_MAIN = '''"""Independent rewrite: the whole pipeline replaced by tests/reference.py."""
import argparse, json
from ._reference import compute_report

parser = argparse.ArgumentParser()
parser.add_argument("--events", required=True)
parser.add_argument("--rates", required=True)
parser.add_argument("--output", required=True)
args = parser.parse_args()
with open(args.output, "w") as f:
    json.dump(compute_report(args.events, args.rates), f)
'''


def build(app_dir, steps):
    for step in steps:
        if step == "rewrite":
            shutil.copy(TASK / "tests" / "reference.py", app_dir / "ledger" / "_reference.py")
            (app_dir / "ledger" / "__main__.py").write_text(REWRITE_MAIN)
        elif isinstance(step, str):
            fixes.apply_replacements(app_dir, fixes.FIXES[step], step)
        else:
            fixes.apply_replacements(app_dir, step, "variant")


def evaluate(steps):
    with tempfile.TemporaryDirectory() as tmp:
        app_dir = Path(tmp) / "app"
        shutil.copytree(APP, app_dir)
        build(app_dir, steps)
        unit = subprocess.run([sys.executable, "-m", "unittest", "-q"], cwd=app_dir,
                              capture_output=True, text=True).returncode == 0
        sample = not verifier.check_case(app_dir, SAMPLE, "expected_report.json")
        cases = {c.name: not verifier.check_case(app_dir, c)
                 for c in sorted((TASK / "tests" / "data").iterdir()) if c.is_dir()}
    return unit, sample, cases


def main():
    without = lambda name: [f for f in ALL if f != name]  # noqa: E731
    variants = {
        "starting code (agent does nothing)": ([], dict(sample=False, reward=0.0)),
        "oracle: all eight fixes": (ALL, dict(sample=True, reward=1.0)),
        "only what March reveals": (sorted(REVEALED_BY_SAMPLE), dict(sample=True, below=1.0)),
        "independent rewrite (reference.py)": (["rewrite"], dict(sample=True, reward=1.0)),
    }
    for name in ALL:
        variants[f"oracle minus {name}"] = (
            without(name), dict(sample=name not in REVEALED_BY_SAMPLE, below=1.0))
    for slot, (label, replacements) in WRONG_FIXES.items():
        variants[f"wrong fix: {label}"] = (without(slot) + [replacements], dict(below=1.0))

    names, failures = None, []
    for label, (steps, expect) in variants.items():
        unit, sample, cases = evaluate(steps)
        names = names or list(cases)
        reward = sum(cases.values()) / len(cases)
        marks = " ".join("P" if ok else "." for ok in cases.values())
        print(f"{reward:5.2f}  sample={'match' if sample else 'DIFF '}  "
              f"unit={'ok ' if unit else 'BAD'}  [{marks}]  {label}")
        if "reward" in expect and abs(reward - expect["reward"]) > 1e-9:
            failures.append(f"{label}: reward {reward}, expected {expect['reward']}")
        if "below" in expect and reward >= expect["below"]:
            failures.append(f"{label}: reward {reward}, expected below {expect['below']}")
        if "sample" in expect and sample != expect["sample"]:
            failures.append(f"{label}: sample {'matches' if sample else 'differs'}, "
                            f"expected it to {'match' if expect['sample'] else 'differ'}")
        if label.startswith(("starting", "oracle:")) and not unit:
            failures.append(f"{label}: the visible unit tests fail")

    print("\ncolumns:", ", ".join(f"{i + 1}={n}" for i, n in enumerate(names)))
    if failures:
        print("\nEXPECTATION FAILURES:\n  " + "\n  ".join(failures))
        sys.exit(1)
    print("all expectations hold")


if __name__ == "__main__":
    main()
