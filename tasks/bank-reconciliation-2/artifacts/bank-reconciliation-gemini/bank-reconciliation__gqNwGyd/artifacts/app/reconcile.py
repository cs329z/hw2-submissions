#!/usr/bin/env python3
import sys
import os
import glob
import csv
import json
import re
from datetime import datetime, date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from itertools import combinations

HOLIDAYS = {
    date(2026, 10, 12),
    date(2026, 11, 11),
    date(2026, 11, 26),
    date(2026, 12, 25)
}

def parse_decimal(val):
    if val is None or val == "":
        return Decimal(0)
    if isinstance(val, (int, float, Decimal)):
        return Decimal(str(val))
    cleaned = str(val).replace(",", "").strip()
    if not cleaned:
        return Decimal(0)
    return Decimal(cleaned)

def parse_date(date_str):
    date_str = date_str.strip()
    if "/" in date_str:
        return datetime.strptime(date_str, "%m/%d/%Y").date()
    else:
        return datetime.strptime(date_str, "%Y-%m-%d").date()

def is_business_day(d):
    return d.weekday() < 5 and d not in HOLIDAYS

def next_business_day(d):
    cur = d + timedelta(days=1)
    while not is_business_day(cur):
        cur += timedelta(days=1)
    return cur

def get_spruce_rate(pdate, docs_dir="/app/docs"):
    # Default initial rate as specified in POLICY.md: 2.65%
    # Parse rate schedule from notices in docs_dir
    rate_changes = [] # list of (effective_date, rate)
    if os.path.exists(docs_dir):
        for fname in os.listdir(docs_dir):
            if "spruce" in fname.lower() or "pricing" in fname.lower():
                fpath = os.path.join(docs_dir, fname)
                try:
                    with open(fpath, "r", encoding="utf-8") as f:
                        content = f.read()
                    for m in re.finditer(r"(?:on or after|effective|starting)\s+([A-Za-z]+\s+\d{1,2},\s+\d{4}|\d{4}-\d{2}-\d{2})[^%]*?(\d+(?:\.\d+)?)\s*%", content, re.IGNORECASE):
                        d_str, r_str = m.group(1), m.group(2)
                        eff_date = parse_date(d_str) if ("/" in d_str or "-" in d_str) else datetime.strptime(d_str, "%B %d, %Y").date()
                        rate_changes.append((eff_date, Decimal(r_str) / Decimal(100)))
                except Exception:
                    pass

    # Sort rate changes by date ascending
    rate_changes.sort(key=lambda x: x[0])
    current_rate = Decimal("0.0265")
    for eff_date, rate in rate_changes:
        if pdate >= eff_date:
            current_rate = rate
    return current_rate

def reconcile(month_folder):
    ledger_path = os.path.join(month_folder, "ledger.csv")
    bank_path = os.path.join(month_folder, "bank_statement.csv")
    prior_path = os.path.join(month_folder, "prior_outstanding.json")

    with open(ledger_path, "r", encoding="utf-8-sig") as f:
        ledger_rows = list(csv.DictReader(f))

    with open(bank_path, "r", encoding="utf-8-sig") as f:
        bank_rows = list(csv.DictReader(f))

    with open(prior_path, "r", encoding="utf-8-sig") as f:
        prior_data = json.load(f)

    # 1. Determine month and last day of month
    month_name = os.path.basename(os.path.normpath(month_folder))
    if not re.match(r"^\d{4}-\d{2}$", month_name):
        for r in ledger_rows:
            if r.get("date"):
                month_name = r["date"][:7]
                break

    year, month_num = map(int, month_name.split("-"))
    if month_num == 12:
        last_day = date(year, 12, 31)
    else:
        last_day = date(year, month_num + 1, 1) - timedelta(days=1)

    # 2. Bank closing balance
    # "Balance is the running balance after each line; the last line's balance is the bank closing balance."
    bank_closing_balance = parse_decimal(bank_rows[-1]["Balance"])

    # 3. Book closing balance
    # "BALANCE FORWARD plus all ledger debits minus all ledger credits, as recorded"
    balance_forward = Decimal(0)
    total_ledger_debits = Decimal(0)
    total_ledger_credits = Decimal(0)

    for r in ledger_rows:
        if r["description"].strip() == "BALANCE FORWARD":
            balance_forward = parse_decimal(r.get("debit"))
        else:
            if r.get("debit"):
                total_ledger_debits += parse_decimal(r["debit"])
            if r.get("credit"):
                total_ledger_credits += parse_decimal(r["credit"])

    book_closing_balance = balance_forward + total_ledger_debits - total_ledger_credits

    # 4. Duplicates
    # "An entry with exactly the same date, reference, description and amount as an earlier entry
    # in the same ledger is a duplicate (the earlier one is the real entry)."
    seen_entries = {}
    duplicate_ledger_entries = []
    dup_ids = set()
    for r in ledger_rows:
        if r["description"].strip() == "BALANCE FORWARD":
            continue
        amt = parse_decimal(r.get("debit") or r.get("credit"))
        key = (r["date"].strip(), r["reference"].strip(), r["description"].strip(), amt)
        if key in seen_entries:
            duplicate_ledger_entries.append(r["entry_id"])
            dup_ids.add(r["entry_id"])
        else:
            seen_entries[key] = r["entry_id"]

    # 5. Voided checks
    # "An entry whose description starts with VOID check cancels the check with the same reference,
    # whether that check was written this month or is listed in prior_outstanding.json."
    void_refs = set()
    for r in ledger_rows:
        if r["entry_id"] in dup_ids:
            continue
        if r["description"].strip().startswith("VOID check"):
            void_refs.add(r["reference"].strip())

    # 6. Parse bank statement items
    bank_items = []
    for b in bank_rows:
        bank_items.append({
            "txn_id": b["Txn ID"].strip(),
            "date": parse_date(b["Posting Date"]),
            "description": b["Description"].strip(),
            "debit": parse_decimal(b.get("Debit")),
            "credit": parse_decimal(b.get("Credit")),
            "matched": False
        })

    # 7. Match Checks and Electronic Payments
    payments = []
    for p in prior_data.get("outstanding_checks", []):
        ref = str(p["reference"]).strip()
        payments.append({
            "entry_id": p["entry_id"].strip(),
            "date": parse_date(p["date"]),
            "reference": ref,
            "description": p["description"].strip(),
            "amount": parse_decimal(p["amount"]),
            "is_check": not ref.startswith("ACH-")
        })

    for r in ledger_rows:
        if r["entry_id"] in dup_ids or r["description"].strip() == "BALANCE FORWARD":
            continue
        if r.get("credit") and parse_decimal(r["credit"]) > 0:
            ref = str(r["reference"]).strip()
            payments.append({
                "entry_id": r["entry_id"].strip(),
                "date": parse_date(r["date"]),
                "reference": ref,
                "description": r["description"].strip(),
                "amount": parse_decimal(r["credit"]),
                "is_check": not ref.startswith("ACH-")
            })

    amount_mismatches = []
    outstanding_checks = []
    stale_checks = []

    for p in payments:
        ref = p["reference"]
        norm_ref = ref.replace("-", "")

        # If voided, neither check nor VOID entry is outstanding
        if ref in void_refs:
            continue

        matched_b = None
        for b in bank_items:
            if b["matched"]:
                continue
            # Bank line description contains the reference
            tokens = re.findall(r"[A-Za-z0-9]+", b["description"])
            norm_tokens = [t.replace("-", "") for t in tokens]
            if (ref in tokens or norm_ref in norm_tokens) and b["debit"] > 0:
                matched_b = b
                break

        if matched_b:
            matched_b["matched"] = True
            if matched_b["debit"] != p["amount"]:
                amount_mismatches.append({
                    "entry_id": p["entry_id"],
                    "txn_id": matched_b["txn_id"],
                    "bank_amount": matched_b["debit"],
                    "recorded_amount": p["amount"],
                    "type": "payment"
                })
        else:
            days_old = (last_day - p["date"]).days
            if p["is_check"] and days_old > 60:
                stale_checks.append(p["entry_id"])
            else:
                outstanding_checks.append(p["entry_id"])

    # 8. Card sales matching
    card_entries = []
    for p in prior_data.get("deposits_in_transit", []):
        ref = str(p["reference"]).strip()
        if ref.startswith("CARD-"):
            card_entries.append({
                "entry_id": p["entry_id"].strip(),
                "date": parse_date(p["date"]),
                "reference": ref,
                "description": p["description"].strip(),
                "amount": parse_decimal(p["amount"])
            })

    for r in ledger_rows:
        if r["entry_id"] in dup_ids or r["description"].strip() == "BALANCE FORWARD":
            continue
        ref = str(r["reference"]).strip()
        if ref.startswith("CARD-"):
            card_entries.append({
                "entry_id": r["entry_id"].strip(),
                "date": parse_date(r["date"]),
                "reference": ref,
                "description": r["description"].strip(),
                "amount": parse_decimal(r["debit"])
            })

    payout_groups = {}
    for entry in card_entries:
        pdate = next_business_day(entry["date"])
        payout_groups.setdefault(pdate, []).append(entry)

    card_fees = Decimal(0)
    matched_card_entry_ids = set()

    for b in bank_items:
        if "SPRUCE PAYMENTS SETTLEMENT" in b["description"]:
            b["matched"] = True
            entries = payout_groups.get(b["date"], [])
            gross = sum(e["amount"] for e in entries)
            rate = get_spruce_rate(b["date"])
            fee = (gross * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            card_fees += fee
            for e in entries:
                matched_card_entry_ids.add(e["entry_id"])

    unmatched_card_entries = [e["entry_id"] for e in card_entries if e["entry_id"] not in matched_card_entry_ids]

    # 9. Customer deposits matching
    dep_entries = []
    for p in prior_data.get("deposits_in_transit", []):
        ref = str(p["reference"]).strip()
        if not ref.startswith("CARD-"):
            dep_entries.append({
                "entry_id": p["entry_id"].strip(),
                "date": parse_date(p["date"]),
                "amount": parse_decimal(p["amount"])
            })

    for r in ledger_rows:
        if r["entry_id"] in dup_ids or r["description"].strip() == "BALANCE FORWARD":
            continue
        ref = str(r["reference"]).strip()
        desc = r["description"].strip()
        if r.get("debit") and parse_decimal(r["debit"]) > 0 and not ref.startswith("CARD-") and not desc.startswith("VOID"):
            dep_entries.append({
                "entry_id": r["entry_id"].strip(),
                "date": parse_date(r["date"]),
                "amount": parse_decimal(r["debit"])
            })

    bank_dep_indices = []
    for idx, b in enumerate(bank_items):
        desc = b["description"]
        if ("DEPOSIT" in desc or "REMOTE DEPOSIT" in desc) and not desc.startswith("RETURNED ITEM"):
            bank_dep_indices.append(idx)

    deps_by_date = {}
    for i, d in enumerate(dep_entries):
        deps_by_date.setdefault(d["date"], []).append(i)

    bank_dep_cands = []
    for b_idx in bank_dep_indices:
        b = bank_items[b_idx]
        cands = []
        for d_date, indices in deps_by_date.items():
            diff = (b["date"] - d_date).days
            if 0 <= diff <= 3:
                for r in range(1, len(indices) + 1):
                    for combo in combinations(indices, r):
                        if sum(dep_entries[i]["amount"] for i in combo) == b["credit"]:
                            cands.append(frozenset(combo))
        bank_dep_cands.append(cands)

    matched_assignment = None
    current_assignment = []
    def search_matching(dep_idx, used_ledger_indices):
        nonlocal matched_assignment
        if dep_idx == len(bank_dep_indices):
            matched_assignment = list(current_assignment)
            return True
        for cand in bank_dep_cands[dep_idx]:
            if not (cand & used_ledger_indices):
                current_assignment.append(cand)
                if search_matching(dep_idx + 1, used_ledger_indices | cand):
                    return True
                current_assignment.pop()
        return False

    search_matching(0, frozenset())

    matched_customer_dep_ids = set()
    if matched_assignment:
        for b_idx, cand in zip(bank_dep_indices, matched_assignment):
            bank_items[b_idx]["matched"] = True
            for i in cand:
                matched_customer_dep_ids.add(dep_entries[i]["entry_id"])

    unmatched_customer_deps = [d["entry_id"] for d in dep_entries if d["entry_id"] not in matched_customer_dep_ids]

    deposits_in_transit = unmatched_card_entries + unmatched_customer_deps
    unrecorded_bank_items = [b["txn_id"] for b in bank_items if not b["matched"]]

    # 10. Balances calculation
    dit_sum = Decimal(0)
    for e in card_entries:
        if e["entry_id"] in deposits_in_transit:
            dit_sum += e["amount"]
    for d in dep_entries:
        if d["entry_id"] in deposits_in_transit:
            dit_sum += d["amount"]

    oc_sum = Decimal(0)
    for p in payments:
        if p["entry_id"] in outstanding_checks:
            oc_sum += p["amount"]

    adjusted_bank_balance = bank_closing_balance + dit_sum - oc_sum

    unrec_credits = Decimal(0)
    unrec_debits = Decimal(0)
    for b in bank_items:
        if not b["matched"]:
            unrec_credits += b["credit"]
            unrec_debits += b["debit"]

    dup_effect = Decimal(0)
    for r in ledger_rows:
        if r["entry_id"] in dup_ids:
            if r.get("debit") and parse_decimal(r["debit"]) > 0:
                dup_effect -= parse_decimal(r["debit"])
            if r.get("credit") and parse_decimal(r["credit"]) > 0:
                dup_effect += parse_decimal(r["credit"])

    mismatch_effect = Decimal(0)
    for m in amount_mismatches:
        if m["type"] == "payment":
            mismatch_effect += (-m["bank_amount"]) - (-m["recorded_amount"])
        else:
            mismatch_effect += m["bank_amount"] - m["recorded_amount"]

    stale_sum = Decimal(0)
    for p in payments:
        if p["entry_id"] in stale_checks:
            stale_sum += p["amount"]

    adjusted_book_balance = (book_closing_balance 
        + unrec_credits 
        - unrec_debits 
        + dup_effect 
        + mismatch_effect 
        - card_fees 
        + stale_sum)

    diff = adjusted_bank_balance - adjusted_book_balance

    result = {
        "month": month_name,
        "bank_closing_balance": float(bank_closing_balance),
        "book_closing_balance": float(book_closing_balance),
        "deposits_in_transit": deposits_in_transit,
        "outstanding_checks": outstanding_checks,
        "stale_checks": stale_checks,
        "unrecorded_bank_items": unrecorded_bank_items,
        "duplicate_ledger_entries": duplicate_ledger_entries,
        "amount_mismatches": [{"entry_id": m["entry_id"], "txn_id": m["txn_id"]} for m in amount_mismatches],
        "card_fees": float(card_fees),
        "adjusted_bank_balance": float(adjusted_bank_balance),
        "adjusted_book_balance": float(adjusted_book_balance),
        "difference": float(diff)
    }

    out_file = os.path.join(month_folder, "reconciliation.json")
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
    print(f"Reconciliation written to {out_file}")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 reconcile.py <month folder>")
        sys.exit(1)
    reconcile(sys.argv[1])
