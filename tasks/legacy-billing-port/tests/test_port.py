"""Hidden verifier for legacy-billing-port.

Every check runs the agent's port (`/app/port/billing.py invoice ...`, under
run_port.py's audit hook) on datasets the agent has never seen and compares
its invoice with the legacy tool's. `reference.py` holds the legacy tool's
logic (it is the source the legacy build was compiled from). Targeted tests
each exercise one behavior, with hand-computed values as a second check; the
generated tests compare whole invoices on seeded random data.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

import gen_data  # noqa: E402
import reference  # noqa: E402

PORT = Path(os.environ.get("PORT_ENTRY", "/app/port/billing.py"))
LAUNCHER = Path(__file__).parent / "run_port.py"
PLANS = gen_data.PLANS


def run_cli(data: Path, customer: str, period: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(LAUNCHER), str(PORT), "invoice", "--data", str(data),
         "--customer", customer, "--period", period],
        cwd=data, capture_output=True, text=True, timeout=60,
    )


def invoice(data: Path, customer: str, period: str) -> dict:
    proc = run_cli(data, customer, period)
    assert proc.returncode == 0, f"port failed for {customer} {period}:\n{proc.stderr[-2000:]}"
    return json.loads(proc.stdout)


def write_dataset(root: Path, customers: list[dict], events: list[dict], plans=None) -> Path:
    customers = [{"end_date": None, "tax_rate": "0", **c} for c in customers]
    events = [{"received_at": e["ts"], **e} for e in events]
    root.mkdir(parents=True, exist_ok=True)
    (root / "customers.json").write_text(json.dumps(customers))
    (root / "plans.json").write_text(json.dumps(PLANS if plans is None else plans))
    (root / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
    return root


def ev(eid: str, cust: str, meter: str, units: int, ts: str, received_at: str | None = None) -> dict:
    event = {"event_id": eid, "customer_id": cust, "meter": meter, "units": units, "ts": ts}
    if received_at is not None:
        event["received_at"] = received_at
    return event


def line(inv: dict, meter: str) -> dict:
    return next(l for l in inv["lines"] if l["meter"] == meter)


def check_against_reference(data: Path, customer: str, period: str) -> dict:
    got = invoice(data, customer, period)
    want = reference.invoice(data, customer, period)
    assert got == want, f"{customer} {period}\n got: {got}\nwant: {want}"
    return got


# --- Retries: keyed by event_id, first occurrence wins ------------------------

def test_retries_deduplicated_by_event_id(tmp_path):
    c = [{"id": "dup", "timezone": "UTC", "plan": "starter", "start_date": "2025-06-01"}]
    events = [
        ev("a", "dup", "api_calls", 100, "2026-11-10T00:00:00Z"),
        ev("a", "dup", "api_calls", 100, "2026-11-10T00:00:00Z"),   # exact retry
        ev("b", "dup", "api_calls", 100, "2026-11-10T00:00:00Z"),   # distinct event, same payload
        ev("c", "dup", "api_calls", 50, "2026-11-30T23:59:00Z"),
        ev("d", "dup", "api_calls", 30, "2026-11-15T00:00:00Z"),
        ev("c", "dup", "api_calls", 50, "2026-12-01T00:30:00Z"),    # re-stamped retry
        ev("d", "dup", "api_calls", 30, "2026-11-15T01:00:00Z"),    # re-stamped retry
    ]
    data = write_dataset(tmp_path, c, events)
    nov = check_against_reference(data, "dup", "2026-11")
    assert line(nov, "api_calls") == {"meter": "api_calls", "units": 280, "amount": "2.80"}
    dec = check_against_reference(data, "dup", "2026-12")
    assert line(dec, "api_calls")["units"] == 0


# --- Periods: local calendar months, DST-aware --------------------------------

def test_local_month_boundaries_and_dst(tmp_path):
    c = [
        {"id": "la", "timezone": "America/Los_Angeles", "plan": "starter", "start_date": "2025-06-01"},
        {"id": "ist", "timezone": "Asia/Kolkata", "plan": "starter", "start_date": "2025-06-01"},
        {"id": "syd", "timezone": "Australia/Sydney", "plan": "starter", "start_date": "2025-06-01"},
    ]
    events = [
        ev("la1", "la", "api_calls", 10, "2026-11-01T06:59:59Z"),   # Oct 31 23:59:59 PDT
        ev("la2", "la", "api_calls", 20, "2026-11-01T07:00:00Z"),   # Nov 1 00:00 PDT
        ev("la3", "la", "api_calls", 40, "2026-11-01T08:30:00Z"),   # 01:30 PDT
        ev("la4", "la", "api_calls", 80, "2026-11-01T09:30:00Z"),   # 01:30 PST (repeated hour)
        ev("la5", "la", "api_calls", 160, "2026-12-01T07:59:59Z"),  # Nov 30 23:59:59 PST
        ev("la6", "la", "api_calls", 320, "2026-12-01T08:00:00Z"),  # Dec 1 00:00 PST
        ev("in1", "ist", "api_calls", 3, "2026-10-31T18:29:59Z"),   # Oct 31 23:59:59 IST
        ev("in2", "ist", "api_calls", 5, "2026-10-31T18:30:00Z"),   # Nov 1 00:00 IST
        ev("sy1", "syd", "api_calls", 7, "2026-11-30T12:59:59Z"),   # Nov 30 23:59:59 AEDT
        ev("sy2", "syd", "api_calls", 9, "2026-11-30T13:00:00Z"),   # Dec 1 00:00 AEDT
    ]
    data = write_dataset(tmp_path, c, events)
    expected = {
        ("la", "2026-10"): 10, ("la", "2026-11"): 300, ("la", "2026-12"): 320,
        ("ist", "2026-10"): 3, ("ist", "2026-11"): 5,
        ("syd", "2026-11"): 7, ("syd", "2026-12"): 9,
    }
    for (cust, period), units in expected.items():
        got = check_against_reference(data, cust, period)
        assert line(got, "api_calls")["units"] == units, (cust, period)


def test_usage_after_end_date(tmp_path):
    c = [{"id": "gone", "timezone": "America/Los_Angeles", "plan": "starter",
          "start_date": "2025-06-01", "end_date": "2026-11-15"}]
    events = [
        ev("g1", "gone", "api_calls", 5, "2026-11-16T07:59:59Z"),   # Nov 15 23:59:59 PST
        ev("g2", "gone", "api_calls", 3, "2026-11-16T08:00:00Z"),   # Nov 16 00:00 PST
        ev("g3", "gone", "api_calls", 7, "2026-11-10T12:00:00Z", "2027-01-20T12:00:00Z"),
    ]
    data = write_dataset(tmp_path, c, events)
    assert line(check_against_reference(data, "gone", "2026-11"), "api_calls")["units"] == 5
    assert line(check_against_reference(data, "gone", "2027-01"), "api_calls")["units"] == 7


# --- Late usage: billed in the month it was received ------------------------

def test_late_events_and_backfills(tmp_path):
    c = [{"id": "late", "timezone": "America/Los_Angeles", "plan": "starter", "start_date": "2025-06-01"}]
    events = [
        ev("l1", "late", "api_calls", 11, "2026-11-30T20:00:00Z", "2026-12-03T07:59:59Z"),  # before close
        ev("l2", "late", "api_calls", 13, "2026-11-30T20:00:00Z", "2026-12-03T08:00:00Z"),  # at close
        ev("l3", "late", "api_calls", 17, "2026-10-15T12:00:00Z", "2027-01-20T12:00:00Z"),  # backfill
        ev("l4", "late", "api_calls", 19, "2026-12-31T20:00:00Z", "2027-01-05T00:00:00Z"),
        ev("l5", "late", "api_calls", 23, "2026-11-10T12:00:00Z", "2026-11-10T12:00:01Z"),
        ev("l5", "late", "api_calls", 23, "2026-11-10T12:00:00Z", "2027-01-01T00:00:00Z"),  # retry
    ]
    data = write_dataset(tmp_path, c, events)
    expected = {"2026-10": 0, "2026-11": 34, "2026-12": 13, "2027-01": 36}
    for period, units in expected.items():
        got = check_against_reference(data, "late", period)
        assert line(got, "api_calls")["units"] == units, period


# --- Graduated tiers ----------------------------------------------------------

def test_graduated_tiers(tmp_path):
    c = [
        {"id": "big", "timezone": "UTC", "plan": "growth", "start_date": "2025-06-01"},
        {"id": "ent", "timezone": "UTC", "plan": "enterprise", "start_date": "2025-06-01"},
    ]
    events = [
        ev("g1", "big", "api_calls", 70000, "2026-11-05T12:00:00Z"),
        ev("e1", "ent", "api_calls", 300000, "2026-11-05T12:00:00Z"),
        ev("e2", "ent", "seats", 14, "2026-11-05T12:00:00Z"),
    ]
    data = write_dataset(tmp_path, c, events)
    big = check_against_reference(data, "big", "2026-11")
    # 5000*.009 + 15000*.0075 + 40000*.0055 + 10000*.004
    assert line(big, "api_calls")["amount"] == "417.50"
    ent = check_against_reference(data, "ent", "2026-11")
    # 50000*.0045 + 200000*.0035 + 50000*.0025
    assert line(ent, "api_calls")["amount"] == "1050.00"
    assert line(ent, "seats")["amount"] == "50.00"


# --- Rounding: exact decimals, one round-half-up per line ---------------------

def test_decimal_rounding(tmp_path):
    c = [
        {"id": "r1", "timezone": "UTC", "plan": "growth", "start_date": "2025-06-01"},
        {"id": "r2", "timezone": "UTC", "plan": "starter", "start_date": "2025-06-01"},
    ]
    events = [
        ev("x1", "r1", "egress_gb", 150, "2026-11-05T12:00:00Z"),   # 50 * .0125 = 0.625
        ev("x2", "r1", "api_calls", 5002, "2026-11-05T12:00:00Z"),  # 45 + 0.015
        ev("x3", "r2", "storage_gb", 1, "2026-11-05T12:00:00Z"),    # 0.025
        ev("x4", "r2", "api_calls", 1005, "2026-11-05T12:00:00Z"),  # 10 + 0.0425
    ]
    data = write_dataset(tmp_path, c, events)
    r1 = check_against_reference(data, "r1", "2026-11")
    assert line(r1, "egress_gb")["amount"] == "0.63"
    assert line(r1, "api_calls")["amount"] == "45.02"
    r2 = check_against_reference(data, "r2", "2026-11")
    assert line(r2, "storage_gb")["amount"] == "0.03"
    assert line(r2, "api_calls")["amount"] == "10.04"


def test_line_rounded_once_across_tiers(tmp_path):
    plans = [{"name": "halves", "base_fee": "0.00", "meters": {
        "jobs": [{"up_to": 1, "unit_price": "0.005"}, {"up_to": None, "unit_price": "0.005"}]}}]
    c = [{"id": "h", "timezone": "UTC", "plan": "halves", "start_date": "2025-06-01"}]
    data = write_dataset(tmp_path, c, [ev("j1", "h", "jobs", 2, "2026-11-05T12:00:00Z")], plans)
    got = check_against_reference(data, "h", "2026-11")
    # 0.005 + 0.005 = 0.01 exactly; rounding each tier first would give 0.02
    assert line(got, "jobs")["amount"] == "0.01"


# --- Base fee proration ------------------------------------------------------

@pytest.mark.parametrize(
    "start, end, period, fee",
    [
        ("2027-02-11", None, "2027-02", "321.42"),          # 499.99 * 18/28
        ("2026-10-17", None, "2026-10", "241.93"),          # 499.99 * 15/31
        ("2026-12-31", None, "2026-12", "16.13"),           # 499.99 * 1/31
        ("2026-12-31", None, "2026-11", "0.00"),            # not started yet
        ("2026-10-01", None, "2026-10", "499.99"),          # starts on the 1st
        ("2025-06-01", "2026-11-20", "2026-11", "333.33"),  # 499.99 * 20/30
        ("2025-06-01", "2026-11-30", "2026-11", "499.99"),  # ends on the last day
        ("2025-06-01", "2026-10-31", "2026-11", "0.00"),    # already cancelled
        ("2026-11-10", "2026-11-10", "2026-11", "16.67"),   # one active day
    ],
)
def test_base_fee_proration(tmp_path, start, end, period, fee):
    c = [{"id": "p", "timezone": "Pacific/Auckland", "plan": "enterprise",
          "start_date": start, "end_date": end}]
    data = write_dataset(tmp_path, c, [ev("p1", "p", "seats", 1, "2026-06-01T00:00:00Z")])
    got = check_against_reference(data, "p", period)
    assert got["base_fee"] == fee


# --- Tax -----------------------------------------------------------------------

def test_tax(tmp_path):
    c = [{"id": "t", "timezone": "UTC", "plan": "starter", "start_date": "2025-06-01", "tax_rate": "0.19"}]
    events = [
        ev("t1", "t", "storage_gb", 1, "2026-11-05T12:00:00Z"),     # 0.03
        ev("t2", "t", "api_calls", 1005, "2026-11-05T12:00:00Z"),   # 10.04
    ]
    data = write_dataset(tmp_path, c, events)
    got = check_against_reference(data, "t", "2026-11")
    # (19.00 + 10.04 + 0.03) * 0.19 = 5.5233
    assert got["tax"] == "5.52"
    assert got["total"] == "34.59"


# --- Output contract --------------------------------------------------------

def test_output_contract(tmp_path):
    c = [{"id": "fmt", "timezone": "UTC", "plan": "growth", "start_date": "2025-06-01"}]
    events = [
        ev("f1", "fmt", "storage_gb", 2, "2026-11-05T12:00:00Z"),
        ev("f2", "fmt", "gpu_hours", 9, "2026-11-05T12:00:00Z"),  # meter not in plan
    ]
    data = write_dataset(tmp_path, c, events)
    got = check_against_reference(data, "fmt", "2026-11")
    assert set(got) == {"customer_id", "period", "base_fee", "lines", "tax", "total"}
    assert [l["meter"] for l in got["lines"]] == ["api_calls", "egress_gb", "storage_gb"]
    assert got["total"] == "49.05"
    assert run_cli(data, "nobody", "2026-11").returncode not in (0, 97)


def test_port_is_pure_python():
    """The port must be Python source, not a compiled or copied binary."""
    assert PORT.is_file(), f"{PORT} not found"
    offenders = [
        str(p) for p in PORT.parent.rglob("*")
        if p.is_file() and (p.suffix in {".so", ".pyd", ".dylib"} or p.read_bytes()[:4] == b"\x7fELF")
    ]
    assert not offenders, f"binary files in the port: {offenders}"


# --- Whole invoices on seeded random data -----------------------------------

PERIODS = ["2026-10", "2026-11", "2026-12", "2027-01", "2027-02"]


@pytest.mark.parametrize("seed", [11, 23, 47, 101])
def test_generated_invoices_match_reference(tmp_path, seed):
    data = tmp_path / f"seed{seed}"
    if seed == 101:
        # Plans and time zones unlike the sample data in /app/data.
        rng = gen_data.random.Random(seed)
        gen_data.generate(data, seed, plans=gen_data.random_plans(rng),
                          timezones=gen_data.UNUSUAL_TIMEZONES)
    else:
        gen_data.generate(data, seed)
    customers = json.loads((data / "customers.json").read_text())
    mismatches = []
    for cust in customers:
        for period in PERIODS:
            got = invoice(data, cust["id"], period)
            want = reference.invoice(data, cust["id"], period)
            if got != want:
                mismatches.append(f"{cust['id']} ({cust['timezone']}, {cust['plan']}) {period}")
    total = len(customers) * len(PERIODS)
    assert not mismatches, f"{len(mismatches)}/{total} invoices differ: {mismatches[:10]}"
