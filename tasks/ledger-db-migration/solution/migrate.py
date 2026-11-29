#!/usr/bin/env python3
"""Reference Ledgerly v1 -> v2 migration (oracle). Implements /app/MIGRATION.md.

Usage: python3 migrate.py <v1_db_path> <v2_db_path>

The verifier keeps an identical copy at tests/reference_migrate.py, and the
environment build uses another identical copy (legacy_engine.py) to record the
legacy engine's output in the snapshot. Section numbers refer to MIGRATION.md.
"""

from __future__ import annotations

import bisect
import calendar
import re
import sqlite3
import sys
from datetime import date, datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

MINOR_DIGITS = {"USD": 2, "EUR": 2, "GBP": 2, "JPY": 0, "KWD": 3, "BHD": 3}  # 2.3

CUSTOMER_STATUS = {"active": "active", "inactive": "inactive", "suspended": "inactive"}  # 1.1

PAYMENT_METHOD = {  # 2.6
    "card": "card",
    "credit card": "card",
    "visa": "card",
    "mastercard": "card",
    "ach": "ach",
    "bank transfer": "ach",
    "wire": "wire",
    "check": "check",
    "cheque": "check",
}

ISO_TS = re.compile(r"(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2}:\d{2})(?:\.\d+)?(Z|[+-]\d{2}:?\d{2})?")
US_TS = re.compile(r"(\d{2})/(\d{2})/(\d{4}) (\d{2}):(\d{2})(?: ([AaPp][Mm]))?")
MONEY_NOISE = re.compile(r"USD|EUR|GBP|JPY|KWD|BHD|[$€£¥\s]")
EUROPEAN_TAIL = re.compile(r",\d{1,2}$")
NET_TERM = re.compile(r"NET\s*(\d+)")


def schema_sql() -> str:
    """The v2 schema: next to this file, in the working directory, or in /app."""
    for candidate in (Path(__file__).with_name("schema_v2.sql"), Path.cwd() / "schema_v2.sql",
                      Path("/app/schema_v2.sql")):
        if candidate.is_file():
            return candidate.read_text()
    raise FileNotFoundError("schema_v2.sql")


# --- Section 3: dates and timestamps -------------------------------------------


def parse_date(raw: str) -> date:
    s = raw.strip()
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d %b %Y"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            pass
    raise ValueError(f"unrecognized date: {raw!r}")


def parse_due(raw: str | None, issued: date) -> date:  # 2.2
    s = (raw or "").strip().upper()
    if not s:
        return issued + timedelta(days=30)
    if m := NET_TERM.fullmatch(s):
        return issued + timedelta(days=int(m[1]))
    if s == "EOM":
        return issued.replace(day=calendar.monthrange(issued.year, issued.month)[1])
    return parse_date(s)


def parse_timestamp(raw: str, tz_name: str) -> datetime:
    """Return an aware datetime in UTC.

    Local times are attached with fold=0, which zoneinfo resolves using the
    offset in effect before a DST transition, both for ambiguous and for
    nonexistent wall-clock times (MIGRATION.md section 3). Fractional seconds
    are dropped by the regex (truncation).
    """
    s = raw.strip()
    if s.isdigit():
        return datetime.fromtimestamp(int(s), tz=timezone.utc)

    if m := ISO_TS.fullmatch(s):
        naive = datetime.strptime(f"{m[1]} {m[2]}", "%Y-%m-%d %H:%M:%S")
        offset = m[3]
        if offset == "Z":
            aware = naive.replace(tzinfo=timezone.utc)
        elif offset:
            digits = offset[1:].replace(":", "")
            sign = 1 if offset[0] == "+" else -1
            delta = timedelta(hours=int(digits[:2]), minutes=int(digits[2:]))
            aware = naive.replace(tzinfo=timezone(sign * delta))
        else:
            aware = naive.replace(tzinfo=ZoneInfo(tz_name))
        return aware.astimezone(timezone.utc)

    if m := US_TS.fullmatch(s):
        month, day, year, hour, minute = map(int, m.groups()[:5])
        if m[6]:  # 12-hour clock
            hour = hour % 12 + (12 if m[6].upper() == "PM" else 0)
        naive = datetime(year, month, day, hour, minute)
        return naive.replace(tzinfo=ZoneInfo(tz_name)).astimezone(timezone.utc)

    raise ValueError(f"unrecognized timestamp: {raw!r}")


def format_utc(ts: datetime) -> str:
    return ts.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# --- Sections 2.3, 2.4, 2.5, 4: money ---------------------------------------------


def parse_money(raw: str) -> Decimal:
    s = MONEY_NOISE.sub("", raw.strip().upper())
    last_comma = s.rfind(",")
    if last_comma >= 0 and (EUROPEAN_TAIL.search(s) or "." in s[:last_comma]):
        s = s.replace(".", "").replace(",", ".")  # European notation
    else:
        s = s.replace(",", "")
    return Decimal(s)


def round_half_up(x: Decimal) -> int:
    return int(x.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def to_minor(amount: Decimal, currency: str) -> int:
    return round_half_up(amount * (10 ** MINOR_DIGITS[currency]))


def line_amount(quantity: str, unit_price: str, discount_pct: str | None, currency: str) -> int:
    discount = Decimal(discount_pct.strip()) if discount_pct and discount_pct.strip() else Decimal(0)
    exact = Decimal(quantity.strip()) * parse_money(unit_price) * (100 - discount) / 100
    return to_minor(exact, currency)


def tax_rate_bp(raw: str | None) -> int:
    s = (raw or "").strip().rstrip("%").strip()
    return int(Decimal(s) * 100) if s else 0


# --- Migration -------------------------------------------------------------------


def migrate(src_path: str, dst_path: str) -> None:
    src = sqlite3.connect(f"file:{src_path}?mode=ro", uri=True)
    issues: set[tuple[str, int, str]] = set()

    # Section 1: customers.
    customers: dict[int, dict] = {}
    for cid, name, email, created_at, tz, status in src.execute(
        "SELECT id, name, email, created_at, timezone, status FROM customers ORDER BY id"
    ):
        tz_name = (tz or "").strip() or "UTC"
        customers[cid] = {
            "id": cid,
            "name": " ".join((name or "").split()),
            "email": (email or "").strip().lower(),
            "timezone": tz_name,
            "status": (status or "").strip().lower(),
            "created": parse_timestamp(created_at, tz_name),
        }

    groups: dict[str, list[dict]] = {}
    for c in customers.values():
        if c["status"] != "deleted":  # 1.2
            groups.setdefault(c["email"], []).append(c)

    survivor_of: dict[int, int] = {}
    v2_customers = []
    for email, members in groups.items():  # 1.5
        members.sort(key=lambda c: (c["created"], c["id"]))
        survivor = members[0]
        statuses = {CUSTOMER_STATUS[m["status"]] for m in members}
        status = "active" if "active" in statuses else "inactive"
        v2_customers.append(
            (survivor["id"], survivor["name"], email, survivor["timezone"], status,
             format_utc(survivor["created"]))
        )
        for m in members:
            survivor_of[m["id"]] = survivor["id"]
        for m in members[1:]:
            issues.add(("customer", m["id"], "merged_duplicate"))

    # Section 2.1 / 2.2: invoices.
    v1_invoice_ids: set[int] = set()
    invoices: dict[int, dict] = {}
    for iid, cust_id, number, currency, issued_on, due_on, status, total in src.execute(
        "SELECT id, customer_id, number, currency, issued_on, due_on, status, total "
        "FROM invoices ORDER BY id"
    ):
        v1_invoice_ids.add(iid)
        if cust_id not in customers:
            issues.add(("invoice", iid, "orphan_customer"))
            continue
        owner = customers[cust_id]
        if owner["status"] == "deleted":
            continue
        cur = currency.strip().upper()
        issued = parse_date(issued_on)
        due = parse_due(due_on, issued)
        invoices[iid] = {
            "id": iid,
            "customer_id": survivor_of[cust_id],
            "number": "INV-%06d" % int(re.sub(r"\D", "", number)),
            "currency": cur,
            "issued_on": issued.isoformat(),
            "issued_date": issued,
            "due_on": due.isoformat(),
            "void": (status or "").strip().lower() == "void",
            "v1_total": to_minor(parse_money(total), cur),
            "timezone": owner["timezone"],  # 1.4
            "subtotal": 0,
            "tax_bases": {},  # tax rate (bp) -> sum of line amounts at that rate
            "credited": 0,
            "paid": 0,
        }

    # Section 2.4 / 2.5: lines and totals.
    v2_lines = []
    for lid, inv_id, description, quantity, unit_price, discount, tax_rate in src.execute(
        "SELECT id, invoice_id, description, quantity, unit_price, discount_pct, tax_rate "
        "FROM invoice_lines ORDER BY id"
    ):
        if inv_id not in v1_invoice_ids:
            issues.add(("invoice_line", lid, "orphan_invoice"))
            continue
        inv = invoices.get(inv_id)
        if inv is None:
            continue
        amount = line_amount(quantity, unit_price, discount, inv["currency"])
        rate = tax_rate_bp(tax_rate)
        inv["subtotal"] += amount
        inv["tax_bases"][rate] = inv["tax_bases"].get(rate, 0) + amount
        v2_lines.append((lid, inv_id, description, amount, rate))

    for inv in invoices.values():
        inv["tax"] = sum(round_half_up(Decimal(base * rate) / 10000) for rate, base in inv["tax_bases"].items())
        inv["total"] = inv["subtotal"] + inv["tax"]
        if inv["v1_total"] != inv["total"]:
            issues.add(("invoice", inv["id"], "total_mismatch"))

    # Section 2.6: payments.
    v1_payment_ids: set[int] = set()
    payments: dict[int, dict] = {}
    payment_tz: dict[int, str] = {}  # 1.4, for every payment that is migrated or a duplicate
    kept_for: dict[int, int] = {}  # dropped duplicate -> kept payment
    seen: dict[tuple, int] = {}
    for pid, inv_id, cust_id, currency, amount, received_at, method in src.execute(
        "SELECT id, invoice_id, customer_id, currency, amount, received_at, method "
        "FROM payments ORDER BY id"
    ):
        v1_payment_ids.add(pid)
        referenced = inv_id is not None and str(inv_id).strip() != ""
        if referenced:
            if inv_id not in v1_invoice_ids:
                issues.add(("payment", pid, "orphan_invoice"))
                continue
            inv = invoices.get(inv_id)
            if inv is None:  # invoice exists but is not migrated
                continue
            owner_id, cur, tz_name = inv["customer_id"], inv["currency"], inv["timezone"]
        else:
            if cust_id not in customers:
                issues.add(("payment", pid, "orphan_customer"))
                continue
            owner = customers[cust_id]
            if owner["status"] == "deleted":
                continue
            owner_id, cur, tz_name = survivor_of[cust_id], currency.strip().upper(), owner["timezone"]
        amount_minor = to_minor(parse_money(amount), cur)
        received = parse_timestamp(received_at, tz_name)
        payment_tz[pid] = tz_name
        target = ("invoice", inv_id) if referenced else ("customer", owner_id, cur)
        key = (target, amount_minor, received)
        if key in seen:
            issues.add(("payment", pid, "duplicate"))
            kept_for[pid] = seen[key]
            continue
        seen[key] = pid
        payments[pid] = {
            "id": pid, "customer_id": owner_id, "invoice_id": inv_id if referenced else None,
            "currency": cur, "amount": amount_minor, "refunded": 0, "received": received,
            "method": PAYMENT_METHOD[method.strip().lower()],
            # Calendar date on which the money arrived, in the payment's own timezone (1.4).
            "local_date": received.astimezone(ZoneInfo(tz_name)).date(),
        }

    # Section 2.7: refunds.
    refunds_of: dict[int, list[tuple]] = {}
    for rid, pay_id, amount, refunded_at in src.execute(
        "SELECT id, payment_id, amount, refunded_at FROM refunds ORDER BY id"
    ):
        if pay_id not in v1_payment_ids:
            issues.add(("refund", rid, "orphan_payment"))
            continue
        target = kept_for.get(pay_id, pay_id)
        if target not in payments:
            continue
        pay = payments[target]
        when = parse_timestamp(refunded_at, payment_tz[pay_id])
        refunds_of.setdefault(target, []).append((when, rid, to_minor(parse_money(amount), pay["currency"])))
    v2_refunds = []
    for pay_id, items in refunds_of.items():
        pay = payments[pay_id]
        for when, rid, amount_minor in sorted(items):
            if pay["refunded"] + amount_minor > pay["amount"]:
                issues.add(("refund", rid, "exceeds_payment"))
                continue
            pay["refunded"] += amount_minor
            v2_refunds.append((rid, pay_id, amount_minor, format_utc(when)))

    # Section 2.8: credit notes.
    v2_credit_notes = []
    for cn_id, inv_id, amount, issued_on in src.execute(
        "SELECT id, invoice_id, amount, issued_on FROM credit_notes ORDER BY id"
    ):
        if inv_id not in v1_invoice_ids:
            issues.add(("credit_note", cn_id, "orphan_invoice"))
            continue
        inv = invoices.get(inv_id)
        if inv is None:
            continue
        if inv["void"]:
            issues.add(("credit_note", cn_id, "void_invoice"))
            continue
        amount_minor = abs(to_minor(parse_money(amount), inv["currency"]))
        inv["credited"] += amount_minor
        v2_credit_notes.append((cn_id, inv_id, inv["customer_id"], inv["currency"], amount_minor,
                                parse_date(issued_on).isoformat()))

    credit_totals: dict[tuple[int, str], int] = {}
    for inv in invoices.values():
        if inv["credited"] > inv["total"]:
            key = (inv["customer_id"], inv["currency"])
            credit_totals[key] = credit_totals.get(key, 0) + inv["credited"] - inv["total"]
            inv["credited"] = inv["total"]
            issues.add(("invoice", inv["id"], "over_credited"))

    # Section 2.9: allocation, per (customer, currency). This is the legacy engine:
    #   1. Each referenced payment, in (received_at, id) order, goes to its own invoice, up to what
    #      is open on it (void invoices take nothing); the rest is excess.
    #   2. Credit sources (unreferenced payments, excess of referenced ones), in (received_at, id)
    #      order, pay open invoices already issued on the payment's local date (issued_on <= local
    #      date), grouped by due_on, earliest group first. A group the source can pay in full is
    #      paid in full. Otherwise the source is split across the group in proportion to what is
    #      open on each invoice: everyone gets the floor of their share, and the minor units left
    #      over go one each to the largest remainders (ties: lower invoice id).
    #   3. What is left of each source, again in (received_at, id) order, pays any open invoice
    #      (including ones issued later), the same way.
    #   4. Anything still left is the customer's credit in that currency.
    def open_amount(inv: dict) -> int:
        return 0 if inv["void"] else inv["total"] - inv["credited"] - inv["paid"]

    allocations: dict[tuple[int, int], int] = {}

    def allocate(pay_id: int, inv: dict, amount: int) -> None:
        inv["paid"] += amount
        allocations[(pay_id, inv["id"])] = allocations.get((pay_id, inv["id"]), 0) + amount

    def pay_group(source: list, group: list[dict]) -> None:
        pay, left = source
        owed = [(inv, open_amount(inv)) for inv in group]
        total_owed = sum(o for _, o in owed)
        if left >= total_owed:
            for inv, o in owed:
                allocate(pay["id"], inv, o)
            source[1] = left - total_owed
            return
        shares = []
        for inv, o in owed:
            q, r = divmod(left * o, total_owed)
            shares.append([inv, q, r])
        spare = left - sum(s[1] for s in shares)
        for s in sorted(shares, key=lambda s: (-s[2], s[0]["id"]))[:spare]:
            s[1] += 1
        for inv, q, _ in shares:
            if q > 0:
                allocate(pay["id"], inv, q)
        source[1] = 0

    invoices_by_group: dict[tuple[int, str], list[dict]] = {}
    for inv in invoices.values():
        invoices_by_group.setdefault((inv["customer_id"], inv["currency"]), []).append(inv)
    payments_by_group: dict[tuple[int, str], list[dict]] = {}
    for p in payments.values():
        payments_by_group.setdefault((p["customer_id"], p["currency"]), []).append(p)

    for (cust_id, cur), group in sorted(payments_by_group.items()):
        group.sort(key=lambda p: (p["received"], p["id"]))
        sources = []  # [payment, amount left], already in (received_at, id) order
        for p in group:  # step 1
            net = p["amount"] - p["refunded"]
            if p["invoice_id"] is None:
                sources.append([p, net])
                continue
            inv = invoices[p["invoice_id"]]
            applied = min(net, open_amount(inv))
            if applied > 0:
                allocate(p["id"], inv, applied)
            if net > applied:
                sources.append([p, net - applied])
        targets = sorted(invoices_by_group.get((cust_id, cur), []),
                         key=lambda inv: (inv["due_on"], inv["id"]))
        for only_issued in (True, False):  # steps 2 and 3
            for source in sources:
                pay = source[0]
                if source[1] == 0:
                    continue
                eligible = [inv for inv in targets if open_amount(inv) > 0
                            and not (only_issued and inv["issued_date"] > pay["local_date"])]
                i = 0
                while i < len(eligible) and source[1] > 0:
                    j = i
                    while j < len(eligible) and eligible[j]["due_on"] == eligible[i]["due_on"]:
                        j += 1
                    pay_group(source, eligible[i:j])
                    i = j
        left_total = sum(left for _, left in sources)
        if left_total > 0:  # step 4
            credit_totals[(cust_id, cur)] = credit_totals.get((cust_id, cur), 0) + left_total

    v2_payments = [
        (p["id"], p["customer_id"], p["invoice_id"], p["currency"], p["amount"], p["refunded"],
         format_utc(p["received"]), p["method"])
        for p in payments.values()
    ]
    v2_allocations = [(pid, iid, amt) for (pid, iid), amt in sorted(allocations.items())]
    v2_credits = [(cust, cur, amt) for (cust, cur), amt in sorted(credit_totals.items()) if amt > 0]

    # Section 2.11: exchange rates, per currency sorted by (date, id).
    rates: dict[str, list[tuple[date, int, Decimal]]] = {}
    for fx_id, currency, rate_date, rate in src.execute("SELECT id, currency, rate_date, rate FROM fx_rates"):
        rates.setdefault(currency.strip().upper(), []).append((parse_date(rate_date), fx_id, Decimal(rate.strip())))
    rate_keys = {}
    for cur, rows in rates.items():
        rows.sort()
        rate_keys[cur] = [(d, i) for d, i, _ in rows]

    def total_usd(inv: dict) -> int | None:
        if inv["currency"] == "USD":
            return inv["total"]
        keys = rate_keys.get(inv["currency"], [])
        k = bisect.bisect_right(keys, (inv["issued_date"], float("inf"))) - 1
        if k < 0:
            issues.add(("invoice", inv["id"], "missing_fx_rate"))
            return None
        rate = rates[inv["currency"]][k][2]
        return round_half_up(Decimal(inv["total"]) / (10 ** MINOR_DIGITS[inv["currency"]]) * rate * 100)

    # Section 2.10: status.
    v2_invoices = []
    for inv in invoices.values():
        if inv["void"]:
            status = "void"
        elif inv["paid"] + inv["credited"] == inv["total"]:
            status = "paid"
        else:
            status = "open"
        v2_invoices.append(
            (inv["id"], inv["customer_id"], inv["number"], inv["currency"], inv["issued_on"],
             inv["due_on"], status, inv["subtotal"], inv["tax"], inv["total"], inv["credited"],
             inv["paid"], total_usd(inv))
        )

    src.close()

    dst = sqlite3.connect(dst_path)
    dst.executescript(schema_sql())
    with dst:
        dst.executemany("INSERT INTO customers VALUES (?, ?, ?, ?, ?, ?)", v2_customers)
        dst.executemany("INSERT INTO invoices VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", v2_invoices)
        dst.executemany("INSERT INTO invoice_lines VALUES (?, ?, ?, ?, ?)", v2_lines)
        dst.executemany("INSERT INTO payments VALUES (?, ?, ?, ?, ?, ?, ?, ?)", v2_payments)
        dst.executemany("INSERT INTO refunds VALUES (?, ?, ?, ?)", v2_refunds)
        dst.executemany("INSERT INTO credit_notes VALUES (?, ?, ?, ?, ?, ?)", v2_credit_notes)
        dst.executemany("INSERT INTO payment_allocations VALUES (?, ?, ?)", v2_allocations)
        dst.executemany("INSERT INTO customer_credits VALUES (?, ?, ?)", v2_credits)
        dst.executemany("INSERT INTO migration_issues VALUES (?, ?, ?)", sorted(issues))
    dst.close()


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    migrate(argv[1], argv[2])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
