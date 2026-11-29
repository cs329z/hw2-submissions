# A differently written correct solution: integer cents throughout (so the half-up fee is
# exact integer arithmetic), and bank deposits matched by always deciding next the line
# with the fewest combinations still possible, backing up when a line has none left.
import calendar, csv, json, sys
from datetime import date, datetime, timedelta
from itertools import combinations
from pathlib import Path

HOLIDAYS = {"2026-10-12", "2026-11-11", "2026-11-26", "2026-12-25"}


def c(text):
    text = str(text).replace(",", "").strip()
    return round(float(text) * 100) if text else 0


def payday(d):
    d += timedelta(days=1)
    while d.weekday() >= 5 or d.isoformat() in HOLIDAYS:
        d += timedelta(days=1)
    return d


def fee(gross, paid_on):  # 2.65%, or 2.75% for payouts from Nov 1, 2026; half up, in cents
    bp = 275 if paid_on >= date(2026, 11, 1) else 265
    return (gross * bp + 5000) // 10000


def solve(options, used=frozenset(), chosen=None):
    """options: {line: [frozenset of item ids]}. Returns {line: ids} matching every line."""
    chosen = chosen or {}
    left = {l: [o for o in opts if not o & used] for l, opts in options.items() if l not in chosen}
    if not left:
        return chosen
    line = min(left, key=lambda l: len(left[l]))  # most constrained line first
    for option in left[line]:
        found = solve(options, used | option, {**chosen, line: option})
        if found:
            return found
    return None


d = Path(sys.argv[1])
led = list(csv.DictReader(open(d / "ledger.csv")))
bf, led = led[0], led[1:]
start = date.fromisoformat(bf["date"])
month_end = start.replace(day=calendar.monthrange(start.year, start.month)[1])
book = c(bf["debit"]) - c(bf["credit"]) + sum(c(r["debit"]) - c(r["credit"]) for r in led)
bank = list(csv.DictReader(open(d / "bank_statement.csv")))
prior = json.load(open(d / "prior_outstanding.json"))

seen, dups, items = set(), [], []  # items: (id, ref, cents, date, description)
for r in led:
    key = (r["date"], r["reference"], r["description"], r["debit"], r["credit"])
    if key in seen:
        dups.append(r)
        continue
    seen.add(key)
    items.append((r["entry_id"], r["reference"], c(r["debit"]) - c(r["credit"]),
                  date.fromisoformat(r["date"]), r["description"]))
items += [(i["entry_id"], i["reference"], c(i["amount"]), date.fromisoformat(i["date"]), "") for i in prior["deposits_in_transit"]]
items += [(i["entry_id"], i["reference"], -c(i["amount"]), date.fromisoformat(i["date"]), "") for i in prior["outstanding_checks"]]
voided = {it[1] for it in items if it[4].startswith("VOID check")}
items = [it for it in items if it[1] not in voided]
by_id = {it[0]: it for it in items}
cards = [it for it in items if it[1].startswith("CARD-")]
custs = [it for it in items if it[2] > 0 and not it[1].startswith("CARD-")]

amount = {b["Txn ID"]: c(b["Credit"]) - c(b["Debit"]) for b in bank}
posted = {b["Txn ID"]: datetime.strptime(b["Posting Date"], "%m/%d/%Y").date() for b in bank}
line_of, fees = {}, 0
for b in bank:
    t = b["Txn ID"]
    if b["Description"].startswith("SPRUCE PAYMENTS SETTLEMENT"):
        group = [it for it in cards if payday(it[3]) == posted[t]]
        gross = sum(it[2] for it in group)
        if group and gross - fee(gross, posted[t]) == amount[t]:
            fees += fee(gross, posted[t])
            for it in group:
                line_of[it[0]] = t

options = {}
for b in bank:
    t = b["Txn ID"]
    if b["Description"].startswith(("DEPOSIT", "REMOTE DEPOSIT")):
        opts = []
        for day in {it[3] for it in custs if 0 <= (posted[t] - it[3]).days <= 3}:
            same = [it for it in custs if it[3] == day]
            opts += [frozenset(it[0] for it in combo) for n in range(1, len(same) + 1)
                     for combo in combinations(same, n) if sum(it[2] for it in combo) == amount[t]]
        options[t] = opts
for t, ids in (solve(options) or {}).items():
    for i in ids:
        line_of[i] = t

words = {b["Txn ID"]: set(b["Description"].replace("-", "").split()) for b in bank
         if not b["Description"].startswith(("DEPOSIT", "REMOTE DEPOSIT", "RETURNED ITEM", "SPRUCE"))}
for it in items:
    if it[2] < 0:
        t = next((t for t, w in words.items() if it[1].replace("-", "") in w and t not in line_of.values()), None)
        if t:
            line_of[it[0]] = t

matched_lines = set(line_of.values())
open_ = [it for it in items if it[0] not in line_of]
stale = [it for it in open_ if it[2] < 0 and (month_end - it[3]).days >= 61]
outst = [it for it in open_ if it[2] < 0 and it not in stale]
dit = [it for it in open_ if it[2] > 0]
unrec = [t for t in amount if t not in matched_lines]
mm = [(it, line_of[it[0]]) for it in items if it[2] < 0 and it[0] in line_of and amount[line_of[it[0]]] != it[2]]
bank_close = c(bank[-1]["Balance"])
adj_bank = bank_close + sum(it[2] for it in dit) + sum(it[2] for it in outst)
adj_book = (book + sum(amount[t] for t in unrec) - sum(c(r["debit"]) - c(r["credit"]) for r in dups)
            + sum(amount[t] - it[2] for it, t in mm) - fees - sum(it[2] for it in stale))
out = {"month": f"{start.year}-{start.month:02d}", "bank_closing_balance": bank_close / 100,
       "book_closing_balance": book / 100,
       "deposits_in_transit": [it[0] for it in dit], "outstanding_checks": [it[0] for it in outst],
       "stale_checks": [it[0] for it in stale],
       "unrecorded_bank_items": unrec, "duplicate_ledger_entries": [r["entry_id"] for r in dups],
       "amount_mismatches": [{"entry_id": it[0], "txn_id": t} for it, t in mm],
       "card_fees": fees / 100,
       "adjusted_bank_balance": adj_bank / 100, "adjusted_book_balance": adj_book / 100,
       "difference": (adj_bank - adj_book) / 100}
(d / "reconciliation.json").write_text(json.dumps(out, indent=1))
