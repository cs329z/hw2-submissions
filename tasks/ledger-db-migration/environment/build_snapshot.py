#!/usr/bin/env python3
"""Build the production snapshot: /app/data/ledgerly_v1.db (MIGRATION.md 2.9).

Usage: python3 build_snapshot.py <out.db> [--edits-out edits.json]

1. Generate the v1 database (seed 1, 300 customers, no rare situations).
2. Run the legacy engine (an identical copy of the reference migration) on it.
3. Apply the finance team's hand edits to the engine's output: about 3% of the
   customer-currency pairs that have payments, never one of the hand-made
   scenario customers (so every engine rule stays visible in several unedited
   customers). Each edit moves applied money from one invoice to another of the
   same customer and currency, or applies part of the customer's credit to one
   of their invoices. Edits respect what the spec states about the engine.
4. Store the edited output as legacy_allocations / legacy_credits.

The environment build runs this once and then deletes it, generate_v1.py and
legacy_engine.py. --edits-out (used only by local validation) writes the list of
edited customer-currency pairs.
"""

from __future__ import annotations

import argparse
import json
import random
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import generate_v1  # noqa: E402

SEED, CUSTOMERS = 1, 300
EDIT_SHARE = 0.03


def hand_edits(engine_db: Path, protected: set[int], rng: random.Random):
    con = sqlite3.connect(engine_db)
    invoices = {r[0]: {"cust": r[1], "cur": r[2], "void": r[3] == "void", "open": r[4] - r[5] - r[6]}
                for r in con.execute("SELECT id, customer_id, currency, status, total_minor, credited_minor, "
                                     "paid_minor FROM invoices")}
    pay_group = {r[0]: (r[1], r[2]) for r in con.execute("SELECT id, customer_id, currency FROM payments")}
    allocs = {(p, i): a for p, i, a in con.execute("SELECT payment_id, invoice_id, amount_minor FROM payment_allocations")}
    credits = {(c, cur): a for c, cur, a in con.execute("SELECT customer_id, currency, amount_minor FROM customer_credits")}
    con.close()

    groups = sorted({g for g in pay_group.values() if g[0] not in protected})
    target = max(4, round(EDIT_SHARE * len(set(pay_group.values()))))
    rng.shuffle(groups)
    edited = []
    for group in groups:
        if len(edited) == target:
            break
        open_invoices = sorted(i for i, inv in invoices.items()
                               if (inv["cust"], inv["cur"]) == group and not inv["void"] and inv["open"] > 0)
        group_allocs = sorted(k for k in allocs if pay_group[k[0]] == group)
        kind = rng.choice(["move", "credit"]) if group in credits else "move"
        if kind == "move":
            moves = [(k, j) for k in group_allocs if allocs[k] >= 2 for j in open_invoices if j != k[1]]
            if not moves:
                continue
            (p, i), j = rng.choice(moves)
            x = min(invoices[j]["open"], max(1, allocs[(p, i)] // rng.choice([1, 2, 3])))
            allocs[(p, i)] -= x
            if allocs[(p, i)] == 0:
                del allocs[(p, i)]
            allocs[(p, j)] = allocs.get((p, j), 0) + x
            invoices[j]["open"] -= x
            invoices[i]["open"] += x
        else:
            payers = sorted(p for p, g in pay_group.items() if g == group)
            if not open_invoices or not payers:
                continue
            j, p = rng.choice(open_invoices), rng.choice(payers)
            x = min(credits[group], invoices[j]["open"], max(1, credits[group] // rng.choice([1, 2])))
            credits[group] -= x
            if credits[group] == 0:
                del credits[group]
            allocs[(p, j)] = allocs.get((p, j), 0) + x
            invoices[j]["open"] -= x
        edited.append(list(group))
    return allocs, credits, sorted(edited)


def build(out: Path, edits_out: Path | None = None) -> None:
    gen = generate_v1.generate(str(out), SEED, CUSTOMERS, rare=False)
    with tempfile.TemporaryDirectory() as t:
        engine_db = Path(t) / "engine_out.db"
        subprocess.run([sys.executable, str(HERE / "legacy_engine.py"), str(out), str(engine_db)], check=True)
        allocs, credits, edited = hand_edits(engine_db, gen.forced_cids, random.Random(20240229))
    con = sqlite3.connect(out)
    with con:
        con.execute("CREATE TABLE legacy_allocations (payment_id INTEGER, invoice_id INTEGER, amount_minor INTEGER)")
        con.executemany("INSERT INTO legacy_allocations VALUES (?, ?, ?)",
                        [(p, i, a) for (p, i), a in sorted(allocs.items())])
        con.execute("CREATE TABLE legacy_credits (customer_id INTEGER, currency TEXT, amount_minor INTEGER)")
        con.executemany("INSERT INTO legacy_credits VALUES (?, ?, ?)",
                        [(c, cur, a) for (c, cur), a in sorted(credits.items())])
    con.close()
    if edits_out:
        edits_out.write_text(json.dumps(edited))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--edits-out", type=Path)
    args = parser.parse_args()
    build(args.out, args.edits_out)


if __name__ == "__main__":
    main()
