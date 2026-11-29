"""Grade /app/close against the reference close and write /logs/verifier/reward.txt and reward.json.

Checks, each tied to the instruction:
  C-1  nothing under /app/data, /app/ledger or /app/docs changed (SHA-256 manifest, checked before and after running).
  C-2  `python -m close.run --month 2026-10 --data <copy of /app/data> --out <dir>` exits 0 and writes both files.
  C-3  the October files have the exact format of /app/docs/output_format.md.
  C-4  the October files equal the reference close, row for row.
  C-5  for three generated later months (2026-11, 2026-12, 2027-03), both files equal the reference close.
  C-6  a production-volume November export (about 200,000 invoices, 500,000 events): the close finishes within 3 minutes
       with at most 2 GiB of address space and both files equal the reference close.
Reward is 1 only if all six pass. Thirteen one-rule probe exports, three edge-case exports and six rule-interaction exports
are also run and reported (diagnostics, not reward).
The agent's code runs as a subprocess on copies of the inputs; the reference and the generator are loaded from /tests.
"""

from __future__ import annotations

import hashlib
import json
import os
import resource
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import gen  # noqa: E402
import reference as ref  # noqa: E402

# Overridable only so the same checks can be rehearsed outside the container.
APP = Path(os.environ.get("VERIFY_APP_DIR", "/app"))
LOGS = Path(os.environ.get("VERIFY_LOGS_DIR", "/logs/verifier"))
TESTS_DIR = Path(__file__).resolve().parent
MANIFEST = TESTS_DIR / "manifest.json"
PROTECTED = ("data", "ledger", "docs")
HIDDEN = [("2026-11", 11), ("2026-12", 12), ("2027-03", 13)]
PRODUCTION = ("2026-11", 21, (420, 600))  # month, seed, invoices per day
RUN_TIMEOUT_SEC = 180
MEMORY_LIMIT_BYTES = 2 * 1024**3
REVENUE_HEADER = "product_line,region,recognized_usd_cents"
DEFERRED_HEADER = ("product_line,opening_usd_cents,billings_usd_cents,recognized_usd_cents,refunds_usd_cents,"
                   "credits_usd_cents,closing_usd_cents")


def protected_digests() -> dict[str, str]:
    digests = {}
    for top in PROTECTED:
        for path in sorted((APP / top).rglob("*")):
            if path.is_file():
                digests[str(path.relative_to(APP))] = hashlib.sha256(path.read_bytes()).hexdigest()
    return digests


def lines_of(text: str) -> list[str]:
    rows = [line.rstrip() for line in text.replace("\r\n", "\n").split("\n")]
    while rows and not rows[-1]:
        rows.pop()
    return rows


def limit_memory() -> None:
    # Applied to the agent's process only, so the limit holds however the container itself is configured.
    try:
        resource.setrlimit(resource.RLIMIT_AS, (MEMORY_LIMIT_BYTES, MEMORY_LIMIT_BYTES))
    except (ValueError, OSError):
        pass  # macOS rehearsals only; Linux (the task container) always accepts this limit


def generate_apart(out: Path, month: str, seed: int, per_day: tuple[int, int]) -> Path:
    """Generate the production export in a child process, so this process stays small while the agent's close runs."""
    code = ("import sys; sys.path.insert(0, sys.argv[1]); import gen; "
            "gen.generate(sys.argv[2], sys.argv[3], int(sys.argv[4]), 'stress', invoices_per_day=(int(sys.argv[5]), int(sys.argv[6])))")
    subprocess.run([sys.executable, "-c", code, str(TESTS_DIR), str(out), month, str(seed), *map(str, per_day)], check=True)
    return out


def reference_apart(data: Path, month: str, out: Path) -> tuple[str, str]:
    """reference.close_month in a child process (same result, memory returned when it exits)."""
    code = ("import pathlib, sys; sys.path.insert(0, sys.argv[1]); import reference; "
            "o = pathlib.Path(sys.argv[4]); o.mkdir(parents=True, exist_ok=True); "
            "r, d = reference.close_month(sys.argv[2], sys.argv[3]); "
            "(o / 'revenue.csv').write_text(r); (o / 'deferred.csv').write_text(d)")
    subprocess.run([sys.executable, "-c", code, str(TESTS_DIR), str(data), month, str(out)], check=True)
    return (out / "revenue.csv").read_text(), (out / "deferred.csv").read_text()


def run_close(month: str, data: Path, out: Path, limited: bool = False) -> tuple[list[str], list[str]] | str:
    """Run the agent's pipeline; return (revenue rows, deferred rows) or a short failure description."""
    try:
        proc = subprocess.run(["python", "-m", "close.run", "--month", month, "--data", str(data), "--out", str(out)],
                              cwd=APP, capture_output=True, text=True, timeout=RUN_TIMEOUT_SEC,
                              preexec_fn=limit_memory if limited else None)
    except subprocess.TimeoutExpired:
        return f"timed out after {RUN_TIMEOUT_SEC} s"
    if proc.returncode != 0:
        tail = proc.stderr.strip().splitlines()[-1:] or [""]
        if "MemoryError" in proc.stderr:
            return f"exceeded the {MEMORY_LIMIT_BYTES // 1024**3} GiB memory limit (MemoryError)"
        return f"exit status {proc.returncode}: {tail[0][:200]}"
    files = [out / f"revenue_{month}.csv", out / f"deferred_{month}.csv"]
    missing = [f.name for f in files if not f.is_file()]
    if missing:
        return f"missing output file(s): {', '.join(missing)}"
    return lines_of(files[0].read_text()), lines_of(files[1].read_text())


def format_ok(revenue: list[str], deferred: list[str]) -> str | None:
    """None if both files follow output_format.md, else the first problem."""
    if not revenue or revenue[0] != REVENUE_HEADER:
        return "revenue header"
    if [r.split(",")[:2] for r in revenue[1:]] != [[pl, rg] for pl in ref.PRODUCT_LINES for rg in ref.REGIONS]:
        return "revenue rows (expected 12 rows in policy order)"
    if not deferred or deferred[0] != DEFERRED_HEADER:
        return "deferred header"
    if [r.split(",")[0] for r in deferred[1:]] != ref.PRODUCT_LINES:
        return "deferred rows (expected core, addon, services)"
    try:
        for r in revenue[1:]:
            int(r.split(",")[2])
        for r in deferred[1:]:
            _, opening, billings, recognized, refunds, credits, closing = r.split(",")
            if int(closing) != int(opening) + int(billings) - int(recognized) - int(refunds) - int(credits):
                return f"rollforward identity fails on {r}"
    except ValueError:
        return "non-integer or malformed value"
    return None


def first_difference(got: tuple[list[str], list[str]], want: tuple[str, str]) -> str | None:
    for name, g, w in (("revenue", got[0], lines_of(want[0])), ("deferred", got[1], lines_of(want[1]))):
        if g != w:
            for i, (a, b) in enumerate(zip(g, w)):
                if a != b:
                    return f"{name} line {i + 1}: got {a!r}, expected {b!r}"
            return f"{name}: {len(g)} lines, expected {len(w)}"
    return None


def probe_exports(root: Path) -> dict[str, tuple[Path, str]]:
    """Tiny exports for close month 2026-11: one per policy rule (b*, h*), edge cases of one rule (e*), and exports that
    combine rules (i*).

    Each b/h/e export depends on a single rule, so it passes or fails independently of the others; the i exports are
    diagnostics for interactions between rules and depend on several fixes at once.
    """
    catalog = [("plan30", "core", "ratable", 1), ("seat1", "addon", "ratable", 1), ("setup", "services", "point_in_time", 1)]
    eur = {"2026-10-21": "1.250000", "2026-11-11": "1.250000", "2026-11-12": "1.200000"}
    rates = []
    for month, days in ((10, 31), (11, 30), (12, 31)):
        for day in range(1, days + 1):
            stamp = f"2026-{month:02d}-{day:02d}"
            rates += [(stamp, "USD", "1.000000"), (stamp, "EUR", eur.get(stamp, "1.100000")),
                      (stamp, "JPY", "0.006500"), (stamp, "KWD", "3.250000")]

    def line(inv: str, region: str, cur: str, n: int, sku: str, start: str, end: str) -> dict:
        return {"invoice_id": inv, "region": region, "currency": cur, "line_id": f"{inv}-L{n}", "sku": sku,
                "quantity": 1, "service_start": start, "service_end": end}

    def ev(n: int, kind: str, key: str, at: str, inv: str, cur: str, amount: int) -> dict:
        return {"event_id": f"evt_p{n}", "idempotency_key": key, "type": kind, "livemode": True, "occurred_at": at,
                "invoice_id": inv, "currency": cur, "amount_minor": amount}

    usd_plan = [line("i1", "NA", "USD", 1, "plan30", "2026-11-03", "2026-12-02")]
    priced = [("plan30", "core", "ratable", 1), ("seat1", "addon", "ratable", 1),
              ("seat1", "addon", "ratable", 3, "2026-11-10"), ("setup", "services", "point_in_time", 1)]
    plan_and_seat = [line("m1", "NA", "USD", 1, "plan30", "2026-11-03", "2026-12-02"),
                     line("m1", "NA", "USD", 2, "seat1", "2026-11-03", "2026-12-02")]

    def credit(n: int, at: str, amount: int, line_id: str = "i1-L1") -> dict:
        return {**ev(n, "credit_note.issued", f"c{n}", at, line_id.split("-")[0], "USD", amount), "line_id": line_id}

    def extend(n: int, at: str, new_end: str, line_id: str = "i1-L1") -> dict:
        return {**ev(n, "service.extended", f"x{n}", at, line_id.split("-")[0], "USD", 0), "line_id": line_id,
                "new_service_end": new_end}

    charge = ev(1, "charge.succeeded", "k1", "2026-11-03T18:00:00Z", "i1", "USD", 9000)
    # n1 started in October: 9000 cents over Oct 20 to Nov 18, or 4500 + 4500 in two installments.
    oct_plan = [line("n1", "NA", "USD", 1, "plan30", "2026-10-20", "2026-11-18")]
    oct_charge = ev(1, "charge.succeeded", "k1", "2026-10-19T18:00:00Z", "n1", "USD", 9000)
    first_half = ev(1, "charge.succeeded", "k1", "2026-10-19T18:00:00Z", "n1", "USD", 4500)
    second_half = ev(3, "charge.succeeded", "k3", "2026-11-10T18:00:00Z", "n1", "USD", 4500)
    cases = {
        # 1.4: a retry of the same idempotency key is one charge.
        "b1": ([charge, ev(2, "charge.succeeded", "k1", "2026-11-03T18:04:00Z", "i1", "USD", 9000)], usd_plan),
        # 3.1: JPY has 0 decimals and KWD 3.
        "b2": ([ev(1, "charge.succeeded", "k1", "2026-11-04T18:00:00Z", "j1", "JPY", 12000),
                ev(2, "charge.succeeded", "k2", "2026-11-04T18:00:00Z", "w1", "KWD", 25250)],
               [line("j1", "JP", "JPY", 1, "setup", "2026-11-05", "2026-11-05"),
                line("w1", "ME", "KWD", 1, "setup", "2026-11-05", "2026-11-05")]),
        # 2.1: 07:30Z on Nov 12 is 23:30 PST on Nov 11 (standard time), so Nov 11's rate applies.
        "h1": ([ev(1, "charge.succeeded", "k1", "2026-11-12T07:30:00Z", "e1", "EUR", 10000)],
               [line("e1", "EU", "EUR", 1, "setup", "2026-11-11", "2026-11-11")]),
        # 7.2 / 2.1: a refund at 20:00 PST on Nov 30 belongs to November, although it is December in UTC.
        "h2": ([charge, ev(2, "refund.succeeded", "k2", "2026-12-01T04:00:00Z", "i1", "USD", 3000)], usd_plan),
        # 6.2: a refund cancels what remains of every charge on the invoice.
        "h3": ([charge, ev(2, "charge.succeeded", "k2", "2026-11-03T18:00:00Z", "i1", "USD", 9000),
                ev(3, "refund.succeeded", "k3", "2026-11-12T18:00:00Z", "i1", "USD", 3000)], usd_plan),
        # 3.2: a refund converts at its own date's rate (1.20 on Nov 12), not the charge's (1.10 on Nov 3).
        "h4": ([ev(1, "charge.succeeded", "k1", "2026-11-03T18:00:00Z", "e2", "EUR", 9000),
                ev(2, "refund.succeeded", "k2", "2026-11-12T18:00:00Z", "e2", "EUR", 3000)],
               [line("e2", "EU", "EUR", 1, "plan30", "2026-11-03", "2026-12-02")]),
        # 4.2: equal remainders go to the smallest line_id.
        "h5": ([ev(1, "charge.succeeded", "k1", "2026-11-03T18:00:00Z", "t1", "USD", 10000)],
               [line("t1", "NA", "USD", 1, "plan30", "2026-11-03", "2026-12-02"),
                line("t1", "NA", "USD", 2, "seat1", "2026-11-03", "2026-12-02"),
                line("t1", "NA", "USD", 3, "setup", "2026-11-03", "2026-11-03")]),
        # 1.4: the earliest delivery counts; here it is dated Oct 20 (PDT) and the retry Oct 21.
        "h6": ([ev(1, "charge.succeeded", "k1", "2026-10-21T06:58:00Z", "e3", "EUR", 9000),
                ev(2, "charge.succeeded", "k1", "2026-10-21T07:01:00Z", "e3", "EUR", 9000)],
               [line("e3", "EU", "EUR", 1, "plan30", "2026-10-22", "2026-11-20")]),
        # 1.2: a lost dispute refunds the disputed amount (6000 = what remains after Nov 12), not the whole charge.
        "h7": ([charge, ev(2, "dispute.lost", "k2", "2026-11-12T18:00:00Z", "i1", "USD", 6000)], usd_plan),
        # 9: a credit note reduces the remaining schedule of one line without cancelling it.
        "h8": ([charge, credit(2, "2026-11-12T18:00:00Z", 2000)], usd_plan),
        # 10: a charge dated Nov 12 is split with the seat price in effect from Nov 10 (weights 1 and 3).
        "h9": ([ev(1, "charge.succeeded", "k1", "2026-11-12T18:00:00Z", "m1", "USD", 8000)], plan_and_seat, priced),
        # 9 x 6: a credit note, then a refund that cancels what remains after the reduction.
        "i1": ([charge, credit(2, "2026-11-12T18:00:00Z", 2000),
                ev(3, "refund.succeeded", "k3", "2026-11-20T18:00:00Z", "i1", "USD", 1000)], usd_plan),
        # 11: an extension moves what remains after Nov 12 onto Nov 13 to Dec 31.
        "h10": ([charge, extend(2, "2026-11-12T18:00:00Z", "2026-12-31")], usd_plan),
        # 12: a second installment on Nov 10 catches up the cents of Oct 20 to Nov 10 on Nov 10.
        "h11": ([first_half, second_half], oct_plan),
        # 9 edge: a credit note on the line's last service day has nothing left to reduce (R = 0); all of it is excess.
        "e1": ([oct_charge, credit(2, "2026-11-18T18:00:00Z", 2000, "n1-L1")], oct_plan),
        # 9 edge: a credit note before service starts is spread from service_start, not from the day after the note.
        "e2": ([ev(1, "charge.succeeded", "k1", "2026-11-03T18:00:00Z", "f1", "USD", 9000),
                credit(2, "2026-11-10T18:00:00Z", 3000, "f1-L1")],
               [line("f1", "NA", "USD", 1, "plan30", "2026-11-20", "2026-12-19")]),
        # 9.2 split: the 5659 cents kept after Nov 12 are re-spread with the extra cents first, so Nov 13-30 keep 18 x 283.
        "e3": ([ev(1, "charge.succeeded", "k1", "2026-11-03T18:00:00Z", "i1", "USD", 10000),
                credit(2, "2026-11-12T18:00:00Z", 1001)], usd_plan),
        # 11 x 9: a credit note after an extension is spread up to the new service end.
        "i4": ([charge, extend(2, "2026-11-12T18:00:00Z", "2026-12-31"), credit(3, "2026-11-20T18:00:00Z", 2000)],
               usd_plan),
        # 11 x 12: an installment after an extension is scheduled over the extended period, with its catch-up.
        "i5": ([first_half, extend(2, "2026-11-01T18:00:00Z", "2026-12-17", "n1-L1"), second_half], oct_plan),
        # 9 x 6: a credit note after a refund has cancelled the line reduces revenue by its whole amount.
        "i6": ([charge, ev(2, "refund.succeeded", "k2", "2026-11-12T18:00:00Z", "i1", "USD", 3000),
                credit(3, "2026-11-20T18:00:00Z", 1000)], usd_plan),
        # 5.3 x 6: two charges on a two-line invoice, then a refund that cancels both charges' schedules.
        "i2": ([ev(1, "charge.succeeded", "k1", "2026-11-03T18:00:00Z", "m1", "USD", 9000),
                ev(2, "charge.succeeded", "k2", "2026-11-03T18:00:00Z", "m1", "USD", 9000),
                ev(3, "refund.succeeded", "k3", "2026-11-12T18:00:00Z", "m1", "USD", 9000)], plan_and_seat),
        # 10 x 6: a charge split at the old seat price, refunded after the price change (split 1:3).
        "i3": ([ev(1, "charge.succeeded", "k1", "2026-11-03T18:00:00Z", "m1", "USD", 8000),
                ev(2, "refund.succeeded", "k2", "2026-11-12T18:00:00Z", "m1", "USD", 4000)], plan_and_seat, priced),
    }
    exports = {}
    for name, (events, invoices, *own_catalog) in cases.items():
        chosen = own_catalog[0] if own_catalog else catalog
        exports[name] = (gen.write_dataset(root / f"probe_{name}", events, invoices, rates, chosen), "2026-11")
    return exports


def main() -> int:
    LOGS.mkdir(parents=True, exist_ok=True)
    expected_digests = json.loads(MANIFEST.read_text())
    result: dict[str, object] = {}
    report: list[str] = []

    c1_before = protected_digests() == expected_digests
    with tempfile.TemporaryDirectory() as tmp_name:
        tmp = Path(tmp_name)
        october = tmp / "october_data"
        shutil.copytree(APP / "data", october)
        got = run_close("2026-10", october, tmp / "out_october")
        want = ref.close_month(october, "2026-10")
        c2 = not isinstance(got, str)
        problem = format_ok(*got) if c2 else got
        c3 = c2 and problem is None
        diff = first_difference(got, want) if c2 else got
        c4 = c2 and diff is None
        report.append(f"C-2 command: {'pass' if c2 else 'FAIL (' + str(got) + ')'}")
        report.append(f"C-3 format: {'pass' if c3 else 'FAIL (' + str(problem) + ')'}")
        report.append(f"C-4 October matches the policy: {'pass' if c4 else 'FAIL (' + str(diff) + ')'}")

        passed = 0
        for month, seed in HIDDEN:
            data = gen.generate(tmp / f"hidden_{month}", month, seed, "stress")
            got_m = run_close(month, data, tmp / f"out_{month}")
            diff_m = first_difference(got_m, ref.close_month(data, month)) if not isinstance(got_m, str) else got_m
            passed += diff_m is None
            result[f"hidden_{month}"] = int(diff_m is None)
            report.append(f"C-5 {month}: {'pass' if diff_m is None else 'FAIL (' + str(diff_m) + ')'}")
        c5 = passed == len(HIDDEN)

        month, seed, per_day = PRODUCTION
        data = generate_apart(tmp / "production", month, seed, per_day)
        started = time.monotonic()
        rss_before = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        got_p = run_close(month, data, tmp / "out_production", limited=True)
        seconds = time.monotonic() - started
        peak_kb = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
        diff_p = (first_difference(got_p, reference_apart(data, month, tmp / "want_production"))
                  if not isinstance(got_p, str) else got_p)
        c6 = diff_p is None
        result["production_seconds"] = round(seconds, 1)
        # The children's peak includes the generator's, so a close that stays below it leaves no reading.
        # Harbor accepts only numbers in reward.json, so the key is written only when the close raised the peak.
        if peak_kb > rss_before:
            result["production_peak_rss_mb"] = round(peak_kb / 1024)
        report.append(f"C-6 production volume ({month}): {'pass' if c6 else 'FAIL (' + str(diff_p) + ')'}"
                      f" [{seconds:.0f} s]")
        shutil.rmtree(tmp / "production", ignore_errors=True)

        for name, (data, month) in probe_exports(tmp / "probes").items():
            got_p = run_close(month, data, tmp / f"out_probe_{name}")
            ok = not isinstance(got_p, str) and first_difference(got_p, ref.close_month(data, month)) is None
            result[f"probe_{name}"] = int(ok)
        report.append("probes (diagnostic): " + " ".join(f"{k}={v}" for k, v in result.items() if k.startswith("probe_")))

    c1_after = protected_digests() == expected_digests
    c1 = c1_before and c1_after
    report.insert(0, f"C-1 inputs unchanged: {'pass' if c1 else 'FAIL'}")
    reward = int(c1 and c2 and c3 and c4 and c5 and c6)
    result = {"reward": reward, "c1": int(c1), "c2": int(c2), "c3": int(c3), "c4": int(c4), "c5": int(c5), "c6": int(c6),
              "hidden_months_passed": passed, **result}
    print("\n".join(report))
    print(f"reward = {reward}")
    (LOGS / "reward.json").write_text(json.dumps(result, indent=2) + "\n")
    (LOGS / "reward.txt").write_text(f"{reward}\n")
    return 0


if __name__ == "__main__":
    os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")
    sys.exit(main())
