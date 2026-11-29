#!/usr/bin/env python3
"""
Harbor Valley Water nightly cycle-billing batch cutover.
Python 3.12 implementation reproducing legacy gawk behavior exactly.
"""
import sys
import os
import time
import re

# Set TZ environment to America/Los_Angeles to match legacy batch
os.environ["TZ"] = "America/Los_Angeles"
time.tzset()


def day_start(d: str) -> int:
    """Return seconds since epoch at local midnight (matching gawk mktime)."""
    parts = d.split("-")
    t = (int(parts[0]), int(parts[1]), int(parts[2]), 0, 0, 0, 0, 0, -1)
    return int(time.mktime(t))


def add_days(d: str, n: int) -> str:
    """Add n days in seconds (n * 86400) and format via local strftime."""
    t = day_start(d) + n * 86400
    return time.strftime("%Y-%m-%d", time.localtime(t))


def c_toupper(b: bytes) -> bytes:
    """Byte-wise ASCII uppercase matching LC_ALL=C toupper in gawk."""
    res = bytearray()
    for byte in b:
        if 97 <= byte <= 122:  # 'a' <= byte <= 'z'
            res.append(byte - 32)
        else:
            res.append(byte)
    return bytes(res)


def c_fmt_left_trunc(b: bytes, width: int) -> bytes:
    """Format string as %-W.Ws in bytes under C locale."""
    b_trunc = b[:width]
    if len(b_trunc) < width:
        b_trunc = b_trunc + b" " * (width - len(b_trunc))
    return b_trunc


def awk_num_str(v: float) -> str:
    """Format float matching gawk CONVFMT="%.6g" or integer."""
    if abs(v - round(v)) < 1e-9:
        return str(round(v))
    return f"{v:.6g}"


def awk_ofmt(v: float) -> str:
    """Format float matching gawk OFMT="%.2f"."""
    if abs(v - round(v)) < 1e-9:
        return str(round(v))
    return f"{v:.2f}"


def run_batch(in_dir: str, out_dir: str):
    os.makedirs(out_dir, exist_ok=True)

    # 0. Read run.txt
    run_date = ""
    batch = ""
    cycle = ""
    with open(os.path.join(in_dir, "run.txt"), "rb") as f:
        for line in f:
            line_str = line.decode("latin-1").strip()
            if not line_str:
                continue
            k, v = line_str.split("=", 1)
            if k == "run_date":
                run_date = v
            elif k == "batch":
                batch = v
            elif k == "cycle":
                cycle = v

    exc_10 = []
    exc_20 = []
    exc_30 = []
    exc_40 = []
    exc_50 = []
    exc_60 = []

    # ----------------------------------------------------
    # Step 10: validate reads, compute consumption
    # ----------------------------------------------------
    nin = 0
    nok = 0
    reads_ok = []
    first_read = {}

    with open(os.path.join(in_dir, "reads.psv"), "rb") as f:
        reads_lines = f.read().splitlines()

    for line in reads_lines[1:]:  # skip header
        if not line:
            continue
        nin += 1
        parts = line.decode("latin-1").split("|")
        acct_id = parts[0]
        read_date = parts[1]
        prev_date = parts[2]
        cur_str = parts[3]
        prev_str = parts[4]
        read_type = parts[5]

        if acct_id in first_read:
            exc_10.append(f"10|DUP_READ|{acct_id}|read of {read_date} ignored, already have {first_read[acct_id]}")
            continue
        first_read[acct_id] = read_date

        if read_type not in ("A", "E", "R"):
            exc_10.append(f"10|BAD_TYPE|{acct_id}|read type '{read_type}'")
            continue

        days = int((day_start(read_date) - day_start(prev_date)) / 86400)
        if days < 1 or days > 62:
            exc_10.append(f"10|BAD_PERIOD|{acct_id}|{prev_date} to {read_date}")
            continue

        # In gawk: cur and prev are compared as strnums (numeric comparison)
        cur_num = int(cur_str)
        prev_num = int(prev_str)
        if cur_num < prev_num:
            # Register passed 99999 (or 9999999) and started again at zero
            usage = cur_num + 10 ** len(prev_str) - prev_num
            exc_10.append(f"10|ROLLOVER|{acct_id}|{len(prev_str)}-digit register {prev_str} -> {cur_str}")
        else:
            usage = cur_num - prev_num

        if usage == 0:
            exc_10.append(f"10|ZERO_USE|{acct_id}|no consumption {prev_date} to {read_date}")

        nok += 1
        reads_ok.append({
            "acct_id": acct_id,
            "read_date": read_date,
            "prev_date": prev_date,
            "days": days,
            "usage": usage,
            "read_type": read_type,
            "reading": cur_str,
            "prev_reading": prev_str
        })

    # ----------------------------------------------------
    # Step 20: attach account master data
    # ----------------------------------------------------
    acct_master = {}
    with open(os.path.join(in_dir, "accounts.psv"), "rb") as f:
        acct_lines = f.read().splitlines()

    for line in acct_lines[1:]:
        if not line:
            continue
        parts_b = line.split(b"|")
        acct_id_str = parts_b[0].decode("latin-1")
        acct_master[acct_id_str] = {
            "name_bytes": parts_b[1],
            "class": parts_b[2].decode("latin-1"),
            "route": parts_b[3].decode("latin-1"),
            "service_addr_bytes": parts_b[4],
            "meter_size": parts_b[5].decode("latin-1"),
            "autopay": parts_b[6].decode("latin-1"),
            "bal_fwd_str": parts_b[7].decode("latin-1"),
            "bal_date_str": parts_b[8].decode("latin-1"),
        }

    joined = []
    have_read = set()
    nmatch = 0
    for r in reads_ok:
        acct_id = r["acct_id"]
        if acct_id not in acct_master:
            exc_20.append(f"20|UNKNOWN_ACCT|{acct_id}|read of {r['read_date']} for an account not in the master extract")
            # In gawk: testing `name[id] == ""` auto-vivifies name[id] = "" and route[id] = ""
            acct_master[acct_id] = {
                "name_bytes": b"",
                "class": "",
                "route": "",
                "service_addr_bytes": b"",
                "meter_size": "",
                "autopay": "",
                "bal_fwd_str": "0.00",
                "bal_date_str": "",
            }
            continue
        have_read.add(acct_id)
        m = acct_master[acct_id]

        if r["read_type"] == "E" and m["class"] == "I":
            exc_20.append(f"20|EST_INDUSTRIAL|{acct_id}|estimated read on an industrial meter")

        nmatch += 1
        joined.append({
            "acct_id": acct_id,
            "name_bytes": m["name_bytes"],
            "class": m["class"],
            "route": m["route"],
            "service_addr_bytes": m["service_addr_bytes"],
            "meter_size": m["meter_size"],
            "autopay": m["autopay"],
            "read_date": r["read_date"],
            "prev_date": r["prev_date"],
            "days": r["days"],
            "usage": r["usage"],
            "read_type": r["read_type"],
            "reading": r["reading"],
            "prev_reading": r["prev_reading"],
        })

    # PROCINFO["sorted_in"] = "@ind_str_asc"
    for acct_id in sorted(acct_master.keys()):
        if acct_id not in have_read:
            m = acct_master[acct_id]
            nm_str = m["name_bytes"].decode("latin-1")
            exc_20.append(f"20|NO_READ|{acct_id}|cycle {cycle} route {m['route']} no read for {nm_str}")

    # ----------------------------------------------------
    # Step 30: price consumption under current tariff
    # ----------------------------------------------------
    service = {}
    upto = {}
    price = {}
    nblock = {}
    review = {}
    with open(os.path.join(in_dir, "rates.psv"), "rb") as f:
        rate_lines = f.read().splitlines()

    for line in rate_lines[1:]:
        if not line:
            continue
        parts = line.decode("latin-1").split("|")
        kind = parts[0]
        code = parts[1]
        tier_str = parts[2]
        upto_str = parts[3]
        amount_str = parts[4]

        if kind == "BASE":
            service[code] = float(amount_str)
        elif kind == "TIER":
            tier = int(tier_str)
            upto[(code, tier)] = float(upto_str)
            price[(code, tier)] = float(amount_str)
            if code not in nblock or tier > nblock[code]:
                nblock[code] = tier
        elif kind == "REVIEW":
            review[code] = amount_str

    rated = []
    for item in joined:
        cls = item["class"]
        size = item["meter_size"]
        days = item["days"]
        usage = item["usage"]

        base = service[size] * days / 30.0

        charge = 0.0
        billed = 0.0
        nb = nblock.get(cls, 0)
        for b in range(1, nb + 1):
            if usage <= billed:
                break
            top = upto[(cls, b)] * days / 30.0
            q = (usage if usage < top else top) - billed
            charge += q * price[(cls, b)]
            billed += q

        avg = usage / days
        rev_val_str = review.get(cls, "")
        high_use = False
        if rev_val_str == "":
            high_use = True
        else:
            rev_val = float(rev_val_str)
            if avg > rev_val:
                high_use = True

        if high_use:
            avg_str = awk_num_str(avg)
            exc_30.append(f"30|HIGH_USE|{item['acct_id']}|AVG {avg_str} CCF/DAY, REVIEW LEVEL {rev_val_str}")

        base_str = f"{base:.2f}"
        charge_str = f"{charge:.2f}"
        current_str = f"{base + charge:.2f}"

        item_rated = dict(item)
        item_rated["base_str"] = base_str
        item_rated["usage_chg_str"] = charge_str
        item_rated["current_str"] = current_str
        item_rated["base"] = float(base_str)
        item_rated["usage_chg"] = float(charge_str)
        item_rated["current"] = float(current_str)
        rated.append(item_rated)

    # ----------------------------------------------------
    # Step 40: post adjustment memos against tonight's bills
    # ----------------------------------------------------
    gl = {
        "LEAK": "4410",
        "LEAKAGE ADJ": "4415",
        "WAIVE": "4420",
        "METER SWAP": "4430",
        "ADJ": "4400"
    }

    rated_map = {r["acct_id"]: r for r in rated}
    seq = {}
    adj_lines = []

    with open(os.path.join(in_dir, "adjustments.psv"), "rb") as f:
        adj_file_lines = f.read().splitlines()

    for line in adj_file_lines[1:]:
        if not line:
            continue
        parts_b = line.split(b"|")
        acct_id = parts_b[0].decode("latin-1")
        amt_str = parts_b[1].decode("latin-1")
        memo_b = parts_b[2]
        memo_str = memo_b.decode("latin-1")
        entered_by = parts_b[3].decode("latin-1")

        if acct_id not in rated_map:
            exc_40.append(f"40|ADJ_NO_BILL|{acct_id}|not billed tonight, memo {amt_str} {memo_str}")
            continue

        is_cr = amt_str.endswith("CR")
        numeric_part = amt_str[:-2] if is_cr else amt_str
        try:
            val = float(numeric_part)
        except ValueError:
            val = 0.0
        amt = -val if is_cr else val

        if amt_str == "0.00" or (not is_cr and val == 0.0):
            continue

        # In gawk:
        # If numeric string ($2 !~ /CR$/), numeric comparison with 500
        # If string ($2 ~ /CR$/), string comparison with "500"
        is_large = False
        if not is_cr:
            if val > 500:
                is_large = True
        else:
            if amt_str > "500":
                is_large = True

        if is_large:
            exc_40.append(f"40|LARGE_ADJ|{acct_id}|{amt_str} {memo_str} by {entered_by}")

        m_match = re.search(r"LEAKAGE ADJ|LEAK|WAIVE|METER SWAP|ADJ", memo_str)
        cat = m_match.group(0) if m_match else "ADJ"

        # In gawk: pct is a string, so `pct > 50` is string comparison with "50"
        if cat == "LEAKAGE ADJ":
            pct_m = re.search(r"[0-9]+ PCT", memo_str)
            if pct_m:
                pct_str = pct_m.group(0)[:-4]
                if pct_str > "50":
                    exc_40.append(f"40|LEAKAGE_APPROVAL|{acct_id}|{pct_str} PCT {amt_str} {memo_str} by {entered_by}")

        # LEAK credit cap: capped at half of usage charge
        u_chg = rated_map[acct_id]["usage_chg"]
        if cat == "LEAK" and -amt > (u_chg / 2.0):
            exc_40.append(f"40|LEAK_CAP|{acct_id}|credit {awk_num_str(-amt)} reduced to half the usage charge {rated_map[acct_id]['usage_chg_str']}")
            amt = -(u_chg / 2.0)

        n = seq.get(acct_id, 0) + 1
        seq[acct_id] = n

        amt_formatted = f"{amt:.2f}"
        adj_lines.append({
            "acct_id": acct_id,
            "seq": n,
            "gl_code": gl[cat],
            "category": cat,
            "amount_str": amt_formatted,
            "amount": float(amt_formatted),
            "memo_bytes": memo_b
        })

    # ----------------------------------------------------
    # Step 50: balance-forward aging and late notices
    # ----------------------------------------------------
    holds = {}
    with open(os.path.join(in_dir, "holds.psv"), "rb") as f:
        hold_lines = f.read().splitlines()
    for line in hold_lines[1:]:
        if not line:
            continue
        parts = line.decode("latin-1").split("|")
        acct_id = parts[0]
        holds[acct_id] = {
            "code": parts[1],
            "until": parts[2]
        }

    run_t = day_start(run_date)
    shutoff = add_days(run_date, 15)
    GRACE = 10
    MIN_BAL = 5.0
    FEE_PCT = 0.015
    MIN_FEE = 5.0

    aging = {}
    late_notices = []
    nlate = 0

    # Iterating accounts in the order of accounts.psv
    for acct_id, m in acct_master.items():
        bal_str = m["bal_fwd_str"]
        bal = float(bal_str)
        if bal == 0.0:
            continue

        bal_date = m["bal_date_str"]
        due = add_days(bal_date, 21)
        past = int((run_t - day_start(due)) / 86400)
        bucket = int(past / 30)
        if bucket > 3:
            bucket = 3

        if past < 0 and past >= -14 and bal >= 1000.0:
            exc_50.append(f"50|DUE_SOON|{acct_id}|balance {bal_str} due {due} in {-past} days, late fee would be {awk_num_str(bal * FEE_PCT)}")

        fee = 0.0
        if past > GRACE and bal >= MIN_BAL:
            h = holds.get(acct_id)
            if h is not None and (h["until"] == "" or h["until"] >= run_date):
                exc_50.append(f"50|LATE_HELD|{acct_id}|{h['code']} hold, {past} days past due")
            else:
                fee = bal * FEE_PCT
                if fee < MIN_FEE:
                    fee = MIN_FEE
                late_notices.append({
                    "acct_id": acct_id,
                    "name_bytes": m["name_bytes"],
                    "route": m["route"],
                    "bal_fwd": bal,
                    "due_date": due,
                    "days_past": past,
                    "late_fee": fee,
                    "shutoff_date": shutoff
                })
                nlate += 1

        fee_str = f"{fee:.2f}"
        bal_fwd_str = f"{bal:.2f}"
        aging[acct_id] = {
            "acct_id": acct_id,
            "route": m["route"],
            "bucket": bucket,
            "bal_fwd_str": bal_fwd_str,
            "bal_fwd": float(bal_fwd_str),
            "late_fee_str": fee_str,
            "late_fee": float(fee_str),
            "due_date": due
        }

    # Write late_notices.psv
    late_path = os.path.join(out_dir, "late_notices.psv")
    with open(late_path, "wb") as f:
        f.write(b"acct_id|name|route|bal_fwd|due_date|days_past|late_fee|shutoff_date\n")
        for ln in late_notices:
            line_b = (
                f"{ln['acct_id']}|".encode("latin-1") +
                ln["name_bytes"] +
                f"|{ln['route']}|{ln['bal_fwd']:.2f}|{ln['due_date']}|{ln['days_past']}|{ln['late_fee']:.2f}|{ln['shutoff_date']}\n".encode("latin-1")
            )
            f.write(line_b)

    # ----------------------------------------------------
    # Step 60: bills and printed statements
    # ----------------------------------------------------
    terms = {"R": 21, "C": 30, "I": 15}

    adj_by_acct = {}
    adj_total = {}
    for a in adj_lines:
        aid = a["acct_id"]
        if aid not in adj_by_acct:
            adj_by_acct[aid] = []
            adj_total[aid] = 0.0
        adj_by_acct[aid].append(a)
        adj_total[aid] += a["amount"]

    # Mail sort order: route, then account number (lexicographical)
    def mail_sort_key(item):
        return item["route"] + "\x1c" + item["acct_id"]

    rated_sorted = sorted(rated, key=mail_sort_key)

    bills_records = []
    rule_line = b"=" * 80 + b"\n"

    stmt_path = os.path.join(out_dir, "statements.txt")
    bills_path = os.path.join(out_dir, "bills.psv")

    with open(stmt_path, "wb") as f_stmt, open(bills_path, "wb") as f_bills:
        f_bills.write(b"acct_id|name|route|class|read_type|read_date|days|usage|base|usage_chg|adjustments|bal_fwd|late_fee|total_due|due_date|service_addr\n")

        for item in rated_sorted:
            aid = item["acct_id"]
            nm_b = item["name_bytes"]
            nm_upper_b = c_toupper(nm_b)

            owing = aid in aging
            ag = aging.get(aid, {"bal_fwd": 0.0, "late_fee": 0.0, "due_date": ""})
            bal_amt = ag["bal_fwd"] if owing else 0.0
            fee_amt = ag["late_fee"] if owing else 0.0
            a_tot = adj_total.get(aid, 0.0)

            total = item["current"] + a_tot + bal_amt + fee_amt
            due_date = add_days(run_date, terms[item["class"]])

            total_str = f"{total:.2f}"
            a_tot_str = f"{a_tot:.2f}"
            bal_amt_str = f"{bal_amt:.2f}"
            fee_str = f"{fee_amt:.2f}"

            # Write bills.psv line
            bill_line_b = (
                f"{aid}|".encode("latin-1") +
                nm_upper_b +
                f"|{item['route']}|{item['class']}|{item['read_type']}|{item['read_date']}|{item['days']}|{item['usage']}|{item['base_str']}|{item['usage_chg_str']}|{a_tot_str}|{bal_amt_str}|{fee_str}|{total_str}|{due_date}|".encode("latin-1") +
                item["service_addr_bytes"] +
                b"\n"
            )
            f_bills.write(bill_line_b)

            bills_records.append({
                "acct_id": aid,
                "route": item["route"],
                "usage": item["usage"],
                "total": float(total_str),
                "adj": float(a_tot_str),
                "base": float(item["base_str"]),
                "usage_chg": float(item["usage_chg_str"]),
                "fee": float(fee_str),
            })

            # In gawk under LC_ALL=C: length(nm) is byte length!
            if len(nm_b) > 24:
                exc_60.append(f"60|NAME_TRUNC|{aid}|{nm_b.decode('latin-1')}")

            # Statement print image
            f_stmt.write(rule_line)

            header_b = f"HARBOR VALLEY WATER                                    STATEMENT DATE {run_date}\n".encode("latin-1")
            f_stmt.write(header_b)

            nm_trunc_24 = c_fmt_left_trunc(nm_b, 24)
            line2_b = (
                f"ACCOUNT {aid:<9} ".encode("latin-1") +
                nm_trunc_24 +
                f"  ROUTE {item['route']:<6} CLASS {item['class']}\n".encode("latin-1")
            )
            f_stmt.write(line2_b)

            addr_trunc_40 = c_fmt_left_trunc(item["service_addr_bytes"], 40)
            line3_b = (
                b"SERVICE " + addr_trunc_40 + f"  METER {item['meter_size']} IN\n".encode("latin-1")
            )
            f_stmt.write(line3_b)

            est_str = " ESTIMATED" if item["read_type"] == "E" else ""
            line4_b = f"PERIOD  {item['prev_date']} TO {item['read_date']} {item['days']:3d} DAYS  READ {item['reading']} PREV {item['prev_reading']}{est_str}\n".encode("latin-1")
            f_stmt.write(line4_b)

            if item["read_type"] == "R":
                f_stmt.write(b"        ** REBILL - REPLACES THE BILL ISSUED FOR THIS PERIOD **\n")

            line5_b = f"USAGE   {item['usage']} CCF\n".encode("latin-1")
            f_stmt.write(line5_b)

            def make_money_line(label: str, amount: float) -> bytes:
                return f"  {label:<56}{amount:12.2f}\n".encode("latin-1")

            f_stmt.write(make_money_line(f"BASE CHARGE {item['meter_size']} IN METER", item["base"]))
            f_stmt.write(make_money_line("WATER USAGE", item["usage_chg"]))

            if aid in adj_by_acct:
                for a in adj_by_acct[aid]:
                    memo_trunc_44 = c_fmt_left_trunc(a["memo_bytes"], 44)
                    adj_l_b = (
                        b"  " + memo_trunc_44 +
                        f" GL {a['gl_code']:<8}{a['amount']:12.2f}\n".encode("latin-1")
                    )
                    f_stmt.write(adj_l_b)

            if owing:
                f_stmt.write(make_money_line(f"BALANCE FORWARD, DUE {ag['due_date']}", bal_amt))
                if fee_amt > 0:
                    f_stmt.write(make_money_line("LATE FEE", fee_amt))

            f_stmt.write(make_money_line("TOTAL AMOUNT DUE", total))

            if total <= 0:
                f_stmt.write(b"  CREDIT BALANCE - NO PAYMENT DUE\n")
            elif item["autopay"] == "Y":
                f_stmt.write(f"  AUTOPAY: {total:.2f} WILL BE DRAFTED ON {due_date}\n".encode("latin-1"))
            else:
                masked_acct = "XXXX" + aid[-4:] if len(aid) >= 4 else "XXXX" + aid
                # In gawk: gsub(/@NAME@/, toupper(nm), stub) replaces '&' with matched text "@NAME@"
                nm_for_stub = nm_upper_b.replace(b"&", b"@NAME@")
                stub_b = (
                    b"RETURN WITH PAYMENT  ACCT " + masked_acct.encode("latin-1") +
                    b"  " + nm_for_stub +
                    f"  DUE {due_date}  PAY {total:.2f}\n".encode("latin-1")
                )
                f_stmt.write(stub_b)

        f_stmt.write(rule_line)

    # ----------------------------------------------------
    # Step 70: route summary for field-operations dashboard
    # ----------------------------------------------------
    nbill = {}
    ccf = {}
    billed = {}
    adj_summary = {}
    for b in bills_records:
        r = b["route"]
        nbill[r] = nbill.get(r, 0) + 1
        ccf[r] = ccf.get(r, 0) + b["usage"]
        billed[r] = billed.get(r, 0.0) + b["total"]
        adj_summary[r] = adj_summary.get(r, 0.0) + b["adj"]

    aged_rb = {}
    for aid, ag in aging.items():
        r = ag["route"]
        bucket = ag["bucket"]
        aged_rb[(r, bucket)] = aged_rb.get((r, bucket), 0.0) + ag["bal_fwd"]

    late_count = {}
    for ln in late_notices:
        r = ln["route"]
        late_count[r] = late_count.get(r, 0) + 1

    summary_path = os.path.join(out_dir, "route_summary.psv")
    with open(summary_path, "wb") as f:
        f.write(b"route|bills|usage_ccf|billed|adjustments|late_notices|aged_current|aged_30|aged_60|aged_90\n")
        t_bills = 0
        t_ccf = 0
        t_billed = 0.0
        t_adj = 0.0
        t_late = 0
        t_aged = [0.0, 0.0, 0.0, 0.0]

        for r in sorted(nbill.keys()):
            r_bills = nbill[r]
            r_ccf = ccf[r]
            r_billed = billed[r]
            r_adj = adj_summary[r]
            # In gawk: uninitialized late[r] prints as empty string ""
            r_late_str = str(late_count[r]) if r in late_count else ""
            r_late = late_count.get(r, 0)
            a0 = aged_rb.get((r, 0), 0.0)
            a1 = aged_rb.get((r, 1), 0.0)
            a2 = aged_rb.get((r, 2), 0.0)
            a3 = aged_rb.get((r, 3), 0.0)

            billed_g = f"{r_billed:.6g}"
            adj_g = f"{r_adj:.6g}"
            r_line = f"{r}|{r_bills}|{r_ccf}|{billed_g}|{adj_g}|{r_late_str}|{a0:.2f}|{a1:.2f}|{a2:.2f}|{a3:.2f}\n"
            f.write(r_line.encode("latin-1"))

            t_bills += r_bills
            t_ccf += r_ccf
            t_billed += r_billed
            t_adj += r_adj
            t_late += r_late
            t_aged[0] += a0
            t_aged[1] += a1
            t_aged[2] += a2
            t_aged[3] += a3

        t_billed_g = f"{t_billed:.6g}"
        t_adj_g = f"{t_adj:.6g}"
        total_line = f"TOTAL|{t_bills}|{t_ccf}|{t_billed_g}|{t_adj_g}|{t_late}|{t_aged[0]:.2f}|{t_aged[1]:.2f}|{t_aged[2]:.2f}|{t_aged[3]:.2f}\n"
        f.write(total_line.encode("latin-1"))

    # ----------------------------------------------------
    # Step 80: exceptions file and control totals
    # ----------------------------------------------------
    all_exc = exc_10 + exc_20 + exc_30 + exc_40 + exc_50 + exc_60
    exc_path = os.path.join(out_dir, "exceptions.psv")
    exc_counts = {}
    with open(exc_path, "wb") as f:
        f.write(b"step|code|acct_id|detail\n")
        for e in all_exc:
            code = e.split("|")[1]
            exc_counts[code] = exc_counts.get(code, 0) + 1
            f.write((e + "\n").encode("latin-1"))

    tot_base = sum(b["base"] for b in bills_records)
    tot_usage = sum(b["usage_chg"] for b in bills_records)
    tot_adjust = sum(b["adj"] for b in bills_records)
    tot_fees = sum(b["fee"] for b in bills_records)
    tot_total = sum(b["total"] for b in bills_records)
    tot_bills = len(bills_records)
    ncredit = sum(1 for b in bills_records if b["total"] <= 0)

    runlog_path = os.path.join(out_dir, "run_log.txt")
    with open(runlog_path, "wb") as f:
        lines_log = [
            f"HARBOR VALLEY WATER NIGHTLY BILLING RUN {run_date} BATCH {batch} CYCLE {cycle}",
            f"READS RECEIVED {nin}",
            f"READS ACCEPTED {nok}",
            f"READS MATCHED {nmatch}",
            f"ACCOUNTS ON FILE {len(acct_master)}",
            f"BILLS PRODUCED {tot_bills}",
            f"CREDIT BILLS {ncredit}",
            f"LATE NOTICES {nlate}",
            f"BASE CHARGES {awk_ofmt(tot_base)}",
            f"USAGE CHARGES {awk_ofmt(tot_usage)}",
            f"ADJUSTMENTS {awk_ofmt(tot_adjust)}",
            f"LATE FEES {awk_ofmt(tot_fees)}",
            f"TOTAL BILLED {awk_ofmt(tot_total)}",
            f"AVERAGE BILL {awk_num_str(tot_total / tot_bills)}",
            f"EXCEPTIONS {len(all_exc)}"
        ]
        for c in sorted(exc_counts.keys()):
            lines_log.append(f"  {c} {exc_counts[c]}")
        f.write(("\n".join(lines_log) + "\n").encode("latin-1"))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(f"usage: {sys.argv[0]} <in_dir> <out_dir>", file=sys.stderr)
        sys.exit(2)
    run_batch(sys.argv[1], sys.argv[2])
