"""Verifier for usage-billing-audit.

test.sh first deletes the legacy engine. This script then runs a source-only
copy of the agent's /app/billing on the visible dataset and on two hidden
datasets (different customers, events, credits, and prices) for several
months, and compares every invoice to /tests/reference, the same source the
legacy engine was compiled from. It also checks the regenerated
/app/invoices/2026-10.json. Reward is 1 only if everything matches to the cent.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from decimal import Decimal, InvalidOperation
from pathlib import Path

TESTS = Path("/tests")
APP = Path("/app")
sys.path.insert(0, str(TESTS / "reference"))

from billing.invoice import build_invoices  # noqa: E402  (reference implementation)
from billing.loader import load_all  # noqa: E402

CASES = [
    ("visible", "2026-10"),
    ("visible", "2026-11"),
    ("hidden_a", "2026-10"),
    ("hidden_a", "2026-09"),
    ("hidden_a", "2027-01"),
    ("hidden_b", "2026-10"),
    ("hidden_b", "2026-11"),
]


def expected_for(dataset: str, month: str) -> dict:
    events, customers, pricing, credits = load_all(TESTS / "data" / dataset)
    return build_invoices(events, customers, pricing, month, credits)


def normalize_lines(lines) -> dict:
    out = {}
    for line in lines:
        item = line["item"]
        if item in out:
            raise ValueError(f"duplicate line item {item!r}")
        try:
            qty = Decimal(str(line["quantity"]))
        except (InvalidOperation, KeyError) as exc:
            raise ValueError(f"bad quantity in line {line!r}") from exc
        amount = line["amount_cents"]
        if not isinstance(amount, int) or isinstance(amount, bool):
            raise ValueError(f"amount_cents must be an integer: {line!r}")
        out[item] = (qty, amount)
    return out


def compare(expected: dict, actual: dict) -> list[str]:
    problems = []
    if actual.get("month") != expected["month"]:
        problems.append(f"month is {actual.get('month')!r}, expected {expected['month']!r}")
    exp_ids = [inv["customer_id"] for inv in expected["invoices"]]
    act_invoices = actual.get("invoices")
    if not isinstance(act_invoices, list):
        return problems + ["'invoices' is missing or not a list"]
    act_ids = [inv.get("customer_id") for inv in act_invoices]
    if act_ids != exp_ids:
        problems.append(f"invoiced customers {act_ids} != expected {exp_ids}")
    act_by_id = {inv.get("customer_id"): inv for inv in act_invoices}
    for exp in expected["invoices"]:
        cid = exp["customer_id"]
        act = act_by_id.get(cid)
        if act is None:
            continue
        for key in ("plan", "subtotal_cents", "tax_cents", "total_cents"):
            if act.get(key) != exp[key]:
                problems.append(f"{cid}: {key} = {act.get(key)!r}, expected {exp[key]!r}")
        try:
            act_lines = normalize_lines(act.get("lines", []))
        except (ValueError, TypeError) as exc:
            problems.append(f"{cid}: {exc}")
            continue
        exp_lines = normalize_lines(exp["lines"])
        if act_lines != exp_lines:
            problems.append(
                f"{cid}: lines {[(k, str(q), a) for k, (q, a) in act_lines.items()]} "
                f"!= expected {[(k, str(q), a) for k, (q, a) in exp_lines.items()]}"
            )
    return problems


def run_agent_code(dataset: str, month: str) -> dict:
    """Run a copy of /app/billing holding only its .py files on a fresh data copy."""
    with tempfile.TemporaryDirectory() as tmp:
        code_dir = Path(tmp) / "code"
        shutil.copytree(
            APP / "billing", code_dir / "billing",
            ignore=lambda d, names: [
                n for n in names if not (Path(d, n).is_dir() or n.endswith(".py"))
            ] + [n for n in names if n == "__pycache__"],
        )
        data_dir = Path(tmp) / "data"
        shutil.copytree(TESTS / "data" / dataset, data_dir)
        out = Path(tmp) / "out" / "invoices.json"
        env = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": tmp}
        proc = subprocess.run(
            [sys.executable, "-m", "billing.run", "--data-dir", str(data_dir),
             "--month", month, "--out", str(out)],
            cwd=code_dir, env=env, capture_output=True, text=True, timeout=120,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"billing.run exited {proc.returncode}: {proc.stderr[-2000:]}")
        return json.loads(out.read_text())


def main() -> int:
    failures = 0
    for dataset, month in CASES:
        label = f"{dataset} {month}"
        try:
            problems = compare(expected_for(dataset, month), run_agent_code(dataset, month))
        except Exception as exc:  # noqa: BLE001
            problems = [f"{type(exc).__name__}: {exc}"]
        if problems:
            failures += 1
            print(f"FAIL {label}: {len(problems)} problem(s)")
            for p in problems[:8]:
                print(f"    {p}")
        else:
            print(f"PASS {label}")

    label = "regenerated /app/invoices/2026-10.json"
    try:
        actual = json.loads((APP / "invoices" / "2026-10.json").read_text())
        problems = compare(expected_for("visible", "2026-10"), actual)
    except Exception as exc:  # noqa: BLE001
        problems = [f"{type(exc).__name__}: {exc}"]
    if problems:
        failures += 1
        print(f"FAIL {label}: {len(problems)} problem(s)")
        for p in problems[:8]:
            print(f"    {p}")
    else:
        print(f"PASS {label}")

    total = len(CASES) + 1
    print(f"\n{total - failures}/{total} checks passed")
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
