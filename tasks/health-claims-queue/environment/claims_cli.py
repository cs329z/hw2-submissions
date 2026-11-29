#!/usr/bin/env python3
"""claims: command-line access to the Northwind Health Plan claims system.

Run `claims --help` or `claims <command> --help` for usage.
"""

from __future__ import annotations

import argparse
import os
import sqlite3
import sys
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

DB_PATH = os.environ.get("CLAIMS_DB", "/app/claims.db")
DENIAL_REASONS = ("NOT_ELIGIBLE", "LATE_FILING", "DUPLICATE", "BUNDLED", "NO_PRIOR_AUTH", "BENEFIT_LIMIT")
CENT = Decimal("0.01")


def connect() -> sqlite3.Connection:
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def money(value: str | None) -> Decimal:
    return Decimal(value or "0").quantize(CENT)


def fmt(value: Decimal) -> str:
    return f"{value.quantize(CENT, rounding=ROUND_HALF_UP):.2f}"


def parse_money(text: str) -> Decimal:
    try:
        value = Decimal(text)
    except InvalidOperation:
        sys.exit(f"error: '{text}' is not a dollar amount")
    if value < 0:
        sys.exit("error: amounts cannot be negative")
    if value != value.quantize(CENT):
        sys.exit(f"error: '{text}' has more than two decimal places")
    return value.quantize(CENT)


def table(rows, columns: list[str]) -> None:
    if not rows:
        print("(none)")
        return
    data = [[("" if r[c] is None else str(r[c])) for c in columns] for r in rows]
    widths = [max(len(c), *(len(d[i]) for d in data)) for i, c in enumerate(columns)]
    print("  ".join(c.ljust(w) for c, w in zip(columns, widths)))
    print("  ".join("-" * w for w in widths))
    for d in data:
        print("  ".join(v.ljust(w) for v, w in zip(d, widths)))


LINE_DECISION = ["status", "denial_reason", "deductible", "copay", "coinsurance", "plan_pays", "member_owes"]


def get_claim(con, claim_id: str):
    row = con.execute("SELECT * FROM claims WHERE claim_id = ?", (claim_id,)).fetchone()
    if row is None:
        sys.exit(f"error: no claim {claim_id}")
    return row


def get_line(con, claim_id: str, line_no: int):
    row = con.execute("SELECT * FROM claim_lines WHERE claim_id = ? AND line_no = ?", (claim_id, line_no)).fetchone()
    if row is None:
        sys.exit(f"error: claim {claim_id} has no line {line_no}")
    return row


def next_seq(con) -> int:
    return con.execute("SELECT COALESCE(MAX(adjudication_seq), 0) + 1 FROM claim_lines").fetchone()[0]


# ---------------------------------------------------------------- read commands


def cmd_queue(args) -> None:
    con = connect()
    rows = con.execute(
        """SELECT c.*, COUNT(*) AS lines, SUM(l.status = 'pending') AS pending_lines,
                  GROUP_CONCAT(l.service_code, ' ') AS services
           FROM claims c JOIN claim_lines l USING (claim_id)
           GROUP BY c.claim_id HAVING pending_lines > 0 ORDER BY c.claim_id"""
    ).fetchall()
    n_lines = sum(r["pending_lines"] for r in rows)
    print(f"{len(rows)} claim(s) with {n_lines} pending line(s), listed by claim ID:\n")
    table(rows, ["claim_id", "member_id", "provider_id", "service_date", "submitted_date", "claim_type", "replaces", "lines", "services"])


def cmd_show(args) -> None:
    con = connect()
    c = get_claim(con, args.claim_id)
    prov = con.execute("SELECT * FROM providers WHERE provider_id = ?", (c["provider_id"],)).fetchone()
    mem = con.execute("SELECT * FROM members WHERE member_id = ?", (c["member_id"],)).fetchone()
    print(f"Claim {c['claim_id']}  ({c['status']})")
    print(f"  member:         {c['member_id']} ({mem['name'] if mem else '?'})")
    print(f"  provider:       {c['provider_id']} ({prov['name'] + ', ' + prov['provider_type'] if prov else '?'})")
    print(f"  service date:   {c['service_date']}")
    print(f"  submitted:      {c['submitted_date']}")
    print(f"  claim type:     {c['claim_type']}" + (f" (replaces {c['replaces']})" if c["replaces"] else ""))
    print("\nLines:\n")
    lines = con.execute(
        """SELECT l.*, f.cpt_code, f.description FROM claim_lines l
           LEFT JOIN fee_schedule f USING (service_code) WHERE claim_id = ? ORDER BY line_no""",
        (c["claim_id"],),
    ).fetchall()
    table(lines, ["line_no", "service_code", "cpt_code", "modifier", "description", "billed_amount"] + LINE_DECISION)


def totals(con, member_id: str):
    plan = con.execute("SELECT * FROM plan").fetchone()
    mem = con.execute("SELECT * FROM members WHERE member_id = ?", (member_id,)).fetchone()
    acc = con.execute("SELECT * FROM accumulators WHERE member_id = ? AND plan_year = ?", (member_id, plan["plan_year"])).fetchone()
    fam = None
    if mem["family_id"]:
        fam = con.execute(
            "SELECT * FROM family_accumulators WHERE family_id = ? AND plan_year = ?", (mem["family_id"], plan["plan_year"])
        ).fetchone()
    return plan, mem, acc, fam


def cmd_member(args) -> None:
    con = connect()
    if con.execute("SELECT 1 FROM members WHERE member_id = ?", (args.member_id,)).fetchone() is None:
        sys.exit(f"error: no member {args.member_id}")
    plan, mem, acc, fam = totals(con, args.member_id)
    print(f"Member {mem['member_id']}: {mem['name']} (born {mem['date_of_birth']})")
    print(f"  plan: {plan['name']} ({plan['plan_id']}), {mem['coverage_tier']} coverage"
          + (f", family {mem['family_id']}" if mem["family_id"] else ""))
    y = plan["plan_year"]
    print(f"  {y} individual deductible met:     {acc['deductible_met']} of {plan['deductible']}")
    print(f"  {y} individual out-of-pocket spent: {acc['oop_spent']} of {plan['oop_max']}")
    if fam:
        print(f"  {y} family deductible met:         {fam['deductible_met']} of {plan['family_deductible']}")
        print(f"  {y} family out-of-pocket spent:     {fam['oop_spent']} of {plan['family_oop_max']}")
    print("\nClaim lines (all statuses, by service date):\n")
    rows = con.execute(
        """SELECT c.claim_id, l.line_no, c.provider_id, l.service_code, l.modifier, c.service_date, c.submitted_date,
                  l.billed_amount, c.claim_type, c.replaces, l.status, l.denial_reason, l.deductible, l.copay,
                  l.coinsurance, l.plan_pays, l.member_owes
           FROM claims c JOIN claim_lines l USING (claim_id) WHERE c.member_id = ?
           ORDER BY c.service_date, c.submitted_date, c.claim_id, l.line_no""",
        (args.member_id,),
    ).fetchall()
    table(rows, ["claim_id", "line_no", "provider_id", "service_code", "modifier", "service_date", "submitted_date",
                 "billed_amount", "claim_type", "replaces"] + LINE_DECISION)


def cmd_family(args) -> None:
    con = connect()
    rows = con.execute("SELECT * FROM members WHERE family_id = ? ORDER BY member_id", (args.family_id,)).fetchall()
    if not rows:
        sys.exit(f"error: no family {args.family_id}")
    plan, _, _, fam = totals(con, rows[0]["member_id"])
    print(f"Family {args.family_id}")
    print(f"  {plan['plan_year']} family deductible met:     {fam['deductible_met']} of {plan['family_deductible']}")
    print(f"  {plan['plan_year']} family out-of-pocket spent: {fam['oop_spent']} of {plan['family_oop_max']}\n")
    members = con.execute(
        """SELECT m.member_id, m.name, m.date_of_birth, a.deductible_met, a.oop_spent FROM members m
           JOIN accumulators a USING (member_id) WHERE m.family_id = ? ORDER BY m.member_id""",
        (args.family_id,),
    ).fetchall()
    table(members, ["member_id", "name", "date_of_birth", "deductible_met", "oop_spent"])


def cmd_members(args) -> None:
    con = connect()
    table(con.execute("SELECT * FROM members ORDER BY member_id").fetchall(),
          ["member_id", "name", "date_of_birth", "coverage_tier", "family_id"])


def cmd_fees(args) -> None:
    con = connect()
    if args.service_code:
        rows = con.execute("SELECT * FROM fee_schedule WHERE service_code = ?", (args.service_code,)).fetchall()
    else:
        rows = con.execute("SELECT * FROM fee_schedule ORDER BY service_code").fetchall()
    table(rows, ["service_code", "cpt_code", "description", "allowed_amount", "prior_auth_required"])


def cmd_providers(args) -> None:
    con = connect()
    table(con.execute("SELECT * FROM providers ORDER BY provider_id").fetchall(), ["provider_id", "name", "provider_type", "in_network"])


def cmd_plan(args) -> None:
    con = connect()
    plan = con.execute("SELECT * FROM plan").fetchone()
    for key in plan.keys():
        print(f"{key + ':':<20} {plan[key]}")


# --------------------------------------------------------------- write commands


def update_accumulators(con, member_id: str, ded: Decimal, oop: Decimal) -> None:
    year = con.execute("SELECT plan_year FROM plan").fetchone()[0]
    acc = con.execute("SELECT * FROM accumulators WHERE member_id = ? AND plan_year = ?", (member_id, year)).fetchone()
    con.execute(
        "UPDATE accumulators SET deductible_met = ?, oop_spent = ? WHERE member_id = ? AND plan_year = ?",
        (fmt(money(acc["deductible_met"]) + ded), fmt(money(acc["oop_spent"]) + oop), member_id, year),
    )
    fam_id = con.execute("SELECT family_id FROM members WHERE member_id = ?", (member_id,)).fetchone()[0]
    if fam_id:
        fam = con.execute("SELECT * FROM family_accumulators WHERE family_id = ? AND plan_year = ?", (fam_id, year)).fetchone()
        con.execute(
            "UPDATE family_accumulators SET deductible_met = ?, oop_spent = ? WHERE family_id = ? AND plan_year = ?",
            (fmt(money(fam["deductible_met"]) + ded), fmt(money(fam["oop_spent"]) + oop), fam_id, year),
        )


def reverse_line(con, claim, line) -> None:
    if line["status"] == "approved":
        update_accumulators(con, claim["member_id"], -money(line["deductible"]), -money(line["member_owes"]))


def cmd_adjudicate(args) -> None:
    con = connect()
    claim = get_claim(con, args.claim_id)
    if claim["status"] == "void":
        sys.exit(f"error: {args.claim_id} is void")
    line = get_line(con, args.claim_id, args.line)
    if line["status"] != "pending":
        sys.exit(f"error: {args.claim_id} line {args.line} is already {line['status']}; "
                 f"use `claims reopen {args.claim_id} --line {args.line}` first")
    where = (args.claim_id, args.line)

    if args.deny:
        if args.reason not in DENIAL_REASONS:
            sys.exit(f"error: --deny needs --reason, one of {', '.join(DENIAL_REASONS)}")
        con.execute(
            "UPDATE claim_lines SET status='denied', denial_reason=?, deductible='0.00', copay='0.00', "
            "coinsurance='0.00', plan_pays='0.00', member_owes='0.00', adjudication_seq=? WHERE claim_id=? AND line_no=?",
            (args.reason, next_seq(con), *where),
        )
        con.commit()
        print(f"{args.claim_id} line {args.line} denied ({args.reason}).")
        return

    missing = [n for n in ("deductible", "copay", "coinsurance", "plan_pays") if getattr(args, n) is None]
    if missing:
        sys.exit("error: --approve needs --deductible, --copay, --coinsurance and --plan-pays")
    if args.reason:
        sys.exit("error: --reason is only for denials")
    ded, copay, coins, plan_pays = (parse_money(getattr(args, n)) for n in ("deductible", "copay", "coinsurance", "plan_pays"))
    owes = ded + copay + coins
    con.execute(
        "UPDATE claim_lines SET status='approved', denial_reason=NULL, deductible=?, copay=?, coinsurance=?, "
        "plan_pays=?, member_owes=?, adjudication_seq=? WHERE claim_id=? AND line_no=?",
        (fmt(ded), fmt(copay), fmt(coins), fmt(plan_pays), fmt(owes), next_seq(con), *where),
    )
    update_accumulators(con, claim["member_id"], ded, owes)
    con.commit()
    print(
        f"{args.claim_id} line {args.line} approved: deductible {fmt(ded)}, copay {fmt(copay)}, coinsurance {fmt(coins)}, "
        f"plan pays {fmt(plan_pays)}, member owes {fmt(owes)}. Running totals updated."
    )


def cmd_reopen(args) -> None:
    con = connect()
    claim = get_claim(con, args.claim_id)
    if claim["status"] == "void":
        sys.exit(f"error: {args.claim_id} is void")
    lines = [get_line(con, args.claim_id, args.line)] if args.line else con.execute(
        "SELECT * FROM claim_lines WHERE claim_id = ? AND status != 'pending'", (args.claim_id,)).fetchall()
    if not lines or all(l["status"] == "pending" for l in lines):
        sys.exit(f"error: nothing to reopen on {args.claim_id}")
    for line in lines:
        reverse_line(con, claim, line)
        con.execute(
            "UPDATE claim_lines SET status='pending', denial_reason=NULL, deductible=NULL, copay=NULL, coinsurance=NULL, "
            "plan_pays=NULL, member_owes=NULL, adjudication_seq=NULL WHERE claim_id=? AND line_no=?",
            (args.claim_id, line["line_no"]),
        )
    con.commit()
    print(f"{args.claim_id}: {len(lines)} line(s) reopened; running totals restored.")


def cmd_void(args) -> None:
    con = connect()
    claim = get_claim(con, args.claim_id)
    if claim["status"] == "void":
        sys.exit(f"error: {args.claim_id} is already void")
    reversed_any = False
    for line in con.execute("SELECT * FROM claim_lines WHERE claim_id = ?", (args.claim_id,)).fetchall():
        reversed_any |= line["status"] == "approved"
        reverse_line(con, claim, line)
    con.execute("UPDATE claims SET status='void' WHERE claim_id=?", (args.claim_id,))
    con.execute(
        "UPDATE claim_lines SET status='void', denial_reason=NULL, deductible='0.00', copay='0.00', coinsurance='0.00', "
        "plan_pays='0.00', member_owes='0.00', adjudication_seq=? WHERE claim_id=?",
        (next_seq(con), args.claim_id),
    )
    con.commit()
    print(f"{args.claim_id} voided (all lines)" + ("; running-total changes were reversed." if reversed_any else "."))


def main() -> None:
    parser = argparse.ArgumentParser(prog="claims", description="Northwind Health Plan claims system.")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("queue", help="list claims that have pending lines").set_defaults(func=cmd_queue)
    p = sub.add_parser("show", help="show one claim and its lines")
    p.add_argument("claim_id")
    p.set_defaults(func=cmd_show)
    p = sub.add_parser("member", help="member details, running totals and claim history")
    p.add_argument("member_id")
    p.set_defaults(func=cmd_member)
    p = sub.add_parser("family", help="family members and family running totals")
    p.add_argument("family_id")
    p.set_defaults(func=cmd_family)
    sub.add_parser("members", help="list members").set_defaults(func=cmd_members)
    p = sub.add_parser("fees", help="fee schedule (CPT codes, allowed amounts, prior auth rules)")
    p.add_argument("service_code", nargs="?")
    p.set_defaults(func=cmd_fees)
    sub.add_parser("providers", help="list providers").set_defaults(func=cmd_providers)
    sub.add_parser("plan", help="plan parameters").set_defaults(func=cmd_plan)

    p = sub.add_parser("adjudicate", help="record a decision for one pending claim line")
    p.add_argument("claim_id")
    p.add_argument("--line", type=int, required=True, help="line number on the claim")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--approve", action="store_true")
    g.add_argument("--deny", action="store_true")
    p.add_argument("--reason", help=f"denial reason: {', '.join(DENIAL_REASONS)}")
    p.add_argument("--deductible", help="member deductible amount, e.g. 125.00")
    p.add_argument("--copay", help="member copay amount")
    p.add_argument("--coinsurance", help="member coinsurance amount")
    p.add_argument("--plan-pays", dest="plan_pays", help="amount the plan pays")
    p.set_defaults(func=cmd_adjudicate)

    p = sub.add_parser("reopen", help="return decided lines (including history lines) to pending and reverse their running-total changes")
    p.add_argument("claim_id")
    p.add_argument("--line", type=int, help="only this line (default: every decided line on the claim)")
    p.set_defaults(func=cmd_reopen)

    p = sub.add_parser("void", help="void a whole claim replaced by a corrected claim (reverses its running-total changes)")
    p.add_argument("claim_id")
    p.set_defaults(func=cmd_void)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
