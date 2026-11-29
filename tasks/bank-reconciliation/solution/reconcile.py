"""Reference solution: reconcile a ledger against a bank export following /app/RULES.md.

The three practices RULES.md leaves open were inferred from /app/history:
  * posting window: at most 3 business days after the ledger date, where a business day is
    a Monday-Friday that is not in holidays.txt;
  * wire fee: the bank amount may be at most $30.00 below the invoice's USD value;
  * wire allocation: among all ways of pairing EUR invoices with candidate wires, take the
    one with the most pairs and, among those, the smallest total fee.
They are parameters of reconcile() so tools/identify.py can test alternative hypotheses.

Runs in roughly linear time: bank rows are indexed by amount (in cents) and by reference,
business-day gaps come from a cumulative count, and the wire allocation is solved exactly on
each (small) connected component of the candidate graph.
"""

import argparse
import bisect
import csv
import json
import re
from collections import defaultdict
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

REF_RE = re.compile(r"INV-\d{5}(?!\d)")
CENT = Decimal("0.01")
MONTHS = {m: i for i, m in enumerate(
    ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], 1)}


def parse_bank_amount(text: str) -> Decimal:  # R1
    s = text.strip()
    sign = 1
    if s.endswith(" CR"):
        s = s[:-3]
    elif s.endswith(" DR"):
        s, sign = s[:-3], -1
    if s.startswith("(") and s.endswith(")"):
        s, sign = s[1:-1], -1
    if s.startswith("-"):
        s, sign = s[1:], -1
    s = s.replace("$", "").replace(",", "").strip()
    return sign * Decimal(s)


_date_cache: dict = {}


def parse_bank_date(text: str) -> date:  # R2
    s = text.strip()
    if s in _date_cache:
        return _date_cache[s]
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        d = date.fromisoformat(s)
    elif re.fullmatch(r"\d{2}/\d{2}/\d{4}", s):
        d = datetime.strptime(s, "%m/%d/%Y").date()
    else:
        m = re.fullmatch(r"(\d{2})-([A-Za-z]{3})-(\d{4})", s)
        if not m:
            raise ValueError(f"unrecognised date {text!r}")
        d = date(int(m.group(3)), MONTHS[m.group(2).title()], int(m.group(1)))
    _date_cache[s] = d
    return d


def reference(text: str):  # R7
    m = REF_RE.search(text or "")
    return m.group(0) if m else None


def cents(x: Decimal) -> int:
    return int((x * 100).to_integral_value())


def reconcile(ledger_path, bank_path, rates_path, holidays_path, *, window=3, day_mode="business",
              fee_cap_cents=3000, allocation="optimal") -> dict:
    with open(rates_path, newline="") as f:
        rates = {date.fromisoformat(r["date"]): Decimal(r["eur_usd"]) for r in csv.DictReader(f)}
    with open(holidays_path) as f:
        holidays = {date.fromisoformat(line.strip()) for line in f
                    if line.strip() and not line.lstrip().startswith("#")}

    ledger = []
    with open(ledger_path, newline="") as f:
        for r in csv.DictReader(f):
            d = date.fromisoformat(r["date"])
            amt = Decimal(r["amount"])
            eur = r["currency"] == "EUR"
            usd = (amt * rates[d]).quantize(CENT, rounding=ROUND_HALF_UP) if eur else amt  # R4
            ledger.append({"id": r["entry_id"], "date": d, "usd": cents(usd),
                           "ref": reference(r["memo"]), "eur": eur})

    bank, seen = [], set()
    with open(bank_path, newline="") as f:
        for r in csv.DictReader(f):
            if r["txn_id"] in seen:  # R3
                continue
            seen.add(r["txn_id"])
            bank.append({"id": r["txn_id"], "posted": parse_bank_date(r["posted"]),
                         "amt": cents(parse_bank_amount(r["amount"])), "ref": reference(r["description"]),
                         "wire": r["description"].startswith("INTL WIRE")})

    # Posting window via a cumulative day count: cnt[d] = counted days on or before d.
    all_dates = [e["date"] for e in ledger] + [b["posted"] for b in bank]
    cnt, n, d = {}, 0, min(all_dates) - timedelta(days=1)
    while d <= max(all_dates):
        if day_mode == "calendar" or (d.weekday() < 5 and (day_mode == "weekdays" or d not in holidays)):
            n += 1
        cnt[d] = n
        d += timedelta(days=1)

    def in_window(ledger_date: date, posted: date) -> bool:
        return posted >= ledger_date and cnt[posted] - cnt[ledger_date] <= window

    used: set[str] = set()
    matches: dict[str, list[str]] = {}
    order = sorted((e for e in ledger if not e["eur"]), key=lambda e: (e["date"], e["id"]))

    by_ref = defaultdict(list)
    for b in bank:
        if b["ref"]:
            by_ref[b["ref"]].append(b)
    for e in order:  # Step A
        if not e["ref"]:
            continue
        group = [b for b in by_ref.get(e["ref"], []) if b["id"] not in used]
        if (group and all(in_window(e["date"], b["posted"]) for b in group)
                and abs(sum(b["amt"] for b in group) - e["usd"]) <= 1):
            matches[e["id"]] = sorted(b["id"] for b in group)
            used.update(b["id"] for b in group)

    by_amt = defaultdict(list)
    for b in bank:
        by_amt[b["amt"]].append(b)
    for e in order:  # Step B
        if e["id"] in matches:
            continue
        cands = [b for c in (e["usd"] - 1, e["usd"], e["usd"] + 1) for b in by_amt.get(c, [])
                 if b["id"] not in used and in_window(e["date"], b["posted"])]
        if cands:
            best = min(cands, key=lambda b: (b["posted"], b["id"]))
            matches[e["id"]] = [best["id"]]
            used.add(best["id"])

    # Step C: allocate wires to EUR invoices.
    wires = sorted((b for b in bank if b["wire"] and b["id"] not in used), key=lambda b: abs(b["amt"]))
    wire_abs = [abs(b["amt"]) for b in wires]
    posted = {b["id"]: b["posted"] for b in wires}
    cand: dict[str, list[tuple[str, int]]] = {}
    for e in (e for e in ledger if e["eur"]):
        target = abs(e["usd"])
        lo, hi = bisect.bisect_left(wire_abs, target - fee_cap_cents), bisect.bisect_right(wire_abs, target)
        cs = [(b["id"], target - abs(b["amt"])) for b in wires[lo:hi]
              if (b["amt"] < 0) == (e["usd"] < 0) and in_window(e["date"], b["posted"])]
        if cs:
            cand[e["id"]] = cs

    if allocation != "optimal":  # alternative hypotheses, used only by tools/identify.py
        eorder = sorted((e for e in ledger if e["id"] in cand), key=lambda e: (e["date"], e["id"]))
        if allocation == "cheapest-pair-first":
            for f, b, i in sorted((f, b, i) for i, cs in cand.items() for b, f in cs):
                if b not in used and i not in matches:
                    matches[i] = [b]
                    used.add(b)
        else:
            key = {"greedy-smallest-fee": lambda c: (c[1], posted[c[0]], c[0]),
                   "greedy-earliest-posted": lambda c: (posted[c[0]], c[0])}[allocation]
            for e in eorder:
                cs = [c for c in cand[e["id"]] if c[0] not in used]
                if cs:
                    c = min(cs, key=key)
                    matches[e["id"]] = [c[0]]
                    used.add(c[0])
        cand = {}

    adj = defaultdict(set)
    for eid, cs in cand.items():
        for bid, _ in cs:
            adj[("E", eid)].add(("B", bid))
            adj[("B", bid)].add(("E", eid))
    visited: set = set()
    for start in list(adj):
        if start in visited:
            continue
        comp, stack = [], [start]
        visited.add(start)
        while stack:
            node = stack.pop()
            comp.append(node)
            for nxt in adj[node]:
                if nxt not in visited:
                    visited.add(nxt)
                    stack.append(nxt)
        entries = sorted(x[1] for x in comp if x[0] == "E")
        best = [(-1, 0), ()]  # ((pairs, -fee), chosen pairs)

        def dfs(i: int, taken: frozenset, pairs: int, fee: int, chosen: tuple) -> None:
            if pairs + (len(entries) - i) < best[0][0]:
                return  # cannot reach the best pair count any more
            if i == len(entries):
                if (pairs, -fee) > best[0]:
                    best[0], best[1] = (pairs, -fee), chosen
                return
            for bid, f in cand[entries[i]]:
                if bid not in taken:
                    dfs(i + 1, taken | {bid}, pairs + 1, fee + f, chosen + ((entries[i], bid),))
            dfs(i + 1, taken, pairs, fee, chosen)

        dfs(0, frozenset(), 0, 0, ())
        for eid, bid in best[1]:
            matches[eid] = [bid]
            used.add(bid)

    return {  # Step D
        "matches": [{"ledger_id": k, "bank_ids": matches[k]} for k in sorted(matches)],
        "unmatched_ledger": sorted(e["id"] for e in ledger if e["id"] not in matches),
        "unmatched_bank": sorted(b["id"] for b in bank if b["id"] not in used),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    for name in ("ledger", "bank", "rates", "holidays", "out"):
        ap.add_argument(f"--{name}", required=True)
    a = ap.parse_args()
    out = reconcile(a.ledger, a.bank, a.rates, a.holidays)
    with open(a.out, "w") as f:
        json.dump(out, f, indent=2)


if __name__ == "__main__":
    main()
