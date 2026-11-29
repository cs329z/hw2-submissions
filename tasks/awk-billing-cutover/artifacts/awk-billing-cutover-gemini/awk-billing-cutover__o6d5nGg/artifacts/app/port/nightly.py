#!/usr/bin/env python3
"""Harbor Valley Water nightly cycle-billing batch cutover.

Faithful Python 3.12 reimplementation of the legacy awk batch (10_reads.awk through 80_runlog.awk).
"""

import os
import re
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("America/Los_Angeles")


def day_start(d_str: str) -> int:
    y, m, d = map(int, d_str.split("-"))
    dt = datetime(y, m, d, 0, 0, 0, tzinfo=TZ)
    return int(dt.timestamp())


def add_days(d_str: str, n: int) -> str:
    t = day_start(d_str) + n * 86400
    dt = datetime.fromtimestamp(t, tz=TZ)
    return dt.strftime("%Y-%m-%d")


def awk_ofmt(v: float) -> str:
    """Format float using awk's print behavior when OFMT='%.2f'.

    POSIX awk print: if the expression has an integral value, format as integer;
    otherwise format according to OFMT.
    """
    if v.is_integer() and abs(v) < 1e15:
        return str(int(v))
    return f"{v:.2f}"


def awk_conv(v) -> str:
    """Format float or int according to awk's CONVFMT='%.6g'."""
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        if v.is_integer() and abs(v) < 1e15:
            return str(int(v))
        return f"{v:.6g}"
    return str(v)


def ascii_upper(s: str) -> str:
    """Awk toupper() under LC_ALL=C converts only ASCII a-z to A-Z."""
    return s.translate(str.maketrans("abcdefghijklmnopqrstuvwxyz", "ABCDEFGHIJKLMNOPQRSTUVWXYZ"))


def format_name_24(nm: str) -> bytes:
    """Format name as %-24.24s under LC_ALL=C (byte truncation and space padding)."""
    b = nm.encode("utf-8")[:24]
    return b.ljust(24, b" ")


def run(in_dir: str, out_dir: str):
    os.makedirs(out_dir, exist_ok=True)

    # 0. Read run.txt
    run_date = ""
    batch = ""
    cycle = ""
    with open(os.path.join(in_dir, "run.txt"), "r", encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\r\n")
            if not line:
                continue
            k, v = line.split("=", 1)
            if k == "run_date":
                run_date = v
            elif k == "batch":
                batch = v
            elif k == "cycle":
                cycle = v

    exc_list = []  # list of (step, code, acct_id, detail)

    def exc(step: str, code: str, acct_id: str, detail: str):
        exc_list.append((step, code, acct_id, detail))

    # 10. reads.psv
    # acct_id|read_date|prev_date|reading|prev_reading|read_type
    reads_in = 0
    reads_ok = []
    first_read = {}
    with open(os.path.join(in_dir, "reads.psv"), "r", encoding="utf-8") as f:
        header = f.readline()
        for line in f:
            line = line.rstrip("\r\n")
            if not line:
                continue
            reads_in += 1
            parts = line.split("|")
            acct_id = parts[0]
            r_date = parts[1]
            p_date = parts[2]
            reading = parts[3]
            prev_reading = parts[4]
            read_type = parts[5]

            if acct_id in first_read:
                exc("10", "DUP_READ", acct_id, f"read of {r_date} ignored, already have {first_read[acct_id]}")
                continue
            first_read[acct_id] = r_date

            if read_type not in ("A", "E", "R"):
                exc("10", "BAD_TYPE", acct_id, f"read type '{read_type}'")
                continue

            days = int((day_start(r_date) - day_start(p_date)) / 86400)
            if days < 1 or days > 62:
                exc("10", "BAD_PERIOD", acct_id, f"{p_date} to {r_date}")
                continue

            cur = reading
            prev = prev_reading
            cur_int = int(cur)
            prev_int = int(prev)

            if cur_int < prev_int:
                usage = cur_int + 10 ** len(prev) - prev_int
                exc("10", "ROLLOVER", acct_id, f"{len(prev)}-digit register {prev} -> {cur}")
            else:
                usage = cur_int - prev_int

            if usage == 0:
                exc("10", "ZERO_USE", acct_id, f"no consumption {p_date} to {r_date}")

            reads_ok.append({
                "acct_id": acct_id,
                "read_date": r_date,
                "prev_date": p_date,
                "days": days,
                "usage": usage,
                "read_type": read_type,
                "reading": reading,
                "prev_reading": prev_reading,
            })

    # 20. accounts.psv & join with reads.ok
    # acct_id|name|class|route|service_addr|meter_size|autopay|bal_fwd|bal_date
    accounts = {}
    with open(os.path.join(in_dir, "accounts.psv"), "r", encoding="utf-8") as f:
        header = f.readline()
        for line in f:
            line = line.rstrip("\r\n")
            if not line:
                continue
            parts = line.split("|")
            acct_id = parts[0]
            accounts[acct_id] = {
                "name": parts[1],
                "class": parts[2],
                "route": parts[3],
                "service_addr": parts[4],
                "meter_size": parts[5],
                "autopay": parts[6],
                "bal_fwd": parts[7],
                "bal_date": parts[8],
            }

    joined = []
    have_read = set()
    for r in reads_ok:
        acct_id = r["acct_id"]
        if acct_id not in accounts:
            exc("20", "UNKNOWN_ACCT", acct_id, f"read of {r['read_date']} for an account not in the master extract")
            # In legacy 20_accounts.awk: `if (name[id] == "")` creates `name[id] = ""` in the array!
            accounts[acct_id] = {
                "name": "",
                "class": "",
                "route": "",
                "service_addr": "",
                "meter_size": "",
                "autopay": "",
                "bal_fwd": "0.00",
                "bal_date": "",
            }
            continue

        have_read.add(acct_id)
        acct = accounts[acct_id]
        if r["read_type"] == "E" and acct["class"] == "I":
            exc("20", "EST_INDUSTRIAL", acct_id, "estimated read on an industrial meter")

        j_rec = {
            "acct_id": acct_id,
            "name": acct["name"],
            "class": acct["class"],
            "route": acct["route"],
            "service_addr": acct["service_addr"],
            "meter_size": acct["meter_size"],
            "autopay": acct["autopay"],
            "read_date": r["read_date"],
            "prev_date": r["prev_date"],
            "days": r["days"],
            "usage": r["usage"],
            "read_type": r["read_type"],
            "reading": r["reading"],
            "prev_reading": r["prev_reading"],
        }
        joined.append(j_rec)

    # 20 END: NO_READ exceptions in @ind_str_asc order of acct_id
    for acct_id in sorted(accounts.keys()):
        if acct_id not in have_read:
            exc("20", "NO_READ", acct_id, f"cycle {cycle} route {accounts[acct_id]['route']} no read for {accounts[acct_id]['name']}")

    # 30. rates.psv & price consumption
    # kind|code|tier|upto|amount
    service = {}
    upto = {}
    price = {}
    nblock = {}
    review = {}
    with open(os.path.join(in_dir, "rates.psv"), "r", encoding="utf-8") as f:
        header = f.readline()
        for line in f:
            line = line.rstrip("\r\n")
            if not line:
                continue
            parts = line.split("|")
            kind, code, tier, up, amt = parts[0], parts[1], parts[2], parts[3], parts[4]
            if kind == "BASE":
                service[code] = float(amt)
            elif kind == "TIER":
                tier_int = int(tier)
                upto[(code, tier_int)] = float(up)
                price[(code, tier_int)] = float(amt)
                if tier_int > nblock.get(code, 0):
                    nblock[code] = tier_int
            elif kind == "REVIEW":
                review[code] = amt

    rated = []
    for j in joined:
        cls = j["class"]
        size = j["meter_size"]
        days = j["days"]
        usage = j["usage"]

        base = service[size] * days / 30.0
        charge = 0.0
        billed = 0.0
        for b in range(1, nblock.get(cls, 0) + 1):
            if usage <= billed:
                break
            top = upto[(cls, b)] * days / 30.0
            q = (usage if usage < top else top) - billed
            charge += q * price[(cls, b)]
            billed += q

        avg = usage / days
        rev_val = review.get(cls, "")
        if rev_val == "":
            # String comparison in awk: avg coerced to string > "" is always true!
            exc("30", "HIGH_USE", j["acct_id"], f"AVG {awk_conv(avg)} CCF/DAY, REVIEW LEVEL ")
        else:
            if avg > float(rev_val):
                exc("30", "HIGH_USE", j["acct_id"], f"AVG {awk_conv(avg)} CCF/DAY, REVIEW LEVEL {rev_val}")

        r_rec = dict(j)
        r_rec["base"] = base
        r_rec["base_str"] = f"{base:.2f}"
        r_rec["usage_chg"] = charge
        r_rec["usage_chg_str"] = f"{charge:.2f}"
        current = base + charge
        r_rec["current"] = current
        r_rec["current_str"] = f"{current:.2f}"
        rated.append(r_rec)

    # 40. adjustments.psv
    # acct_id|amount|memo|entered_by
    usage_chg_by_id = {r["acct_id"]: float(r["usage_chg_str"]) for r in rated}
    usage_chg_str_by_id = {r["acct_id"]: r["usage_chg_str"] for r in rated}

    posted_adjs = {}  # acct_id -> list of posted memos
    adj_total = {}
    memo_cat_pattern = re.compile(r"LEAKAGE ADJ|METER SWAP|WAIVE|LEAK|ADJ")
    pct_pattern = re.compile(r"([0-9]+) PCT")

    gl_map = {
        "LEAK": "4410",
        "LEAKAGE ADJ": "4415",
        "WAIVE": "4420",
        "METER SWAP": "4430",
        "ADJ": "4400",
    }

    with open(os.path.join(in_dir, "adjustments.psv"), "r", encoding="utf-8") as f:
        header = f.readline()
        for line in f:
            line = line.rstrip("\r\n")
            if not line:
                continue
            parts = line.split("|")
            acct_id, amt_raw, memo, entered_by = parts[0], parts[1], parts[2], parts[3]

            if acct_id not in usage_chg_by_id:
                exc("40", "ADJ_NO_BILL", acct_id, f"not billed tonight, memo {amt_raw} {memo}")
                continue

            # In awk: amt = $2 + 0; if ($2 ~ /CR$/) amt = -amt
            if amt_raw.endswith("CR"):
                raw_num = float(amt_raw[:-2])
                amt = -raw_num
            else:
                raw_num = float(amt_raw)
                amt = raw_num

            # In awk: if ($2 == 0) next
            # $2 is strnum only if no CR suffix; if $2 == "0.00CR", in awk "0.00CR" == 0 is FALSE!
            if not amt_raw.endswith("CR"):
                try:
                    if float(amt_raw) == 0.0:
                        continue
                except ValueError:
                    pass

            if raw_num > 500:
                exc("40", "LARGE_ADJ", acct_id, f"{amt_raw} {memo} by {entered_by}")

            m = memo_cat_pattern.search(memo)
            cat = m.group(0) if m else "ADJ"

            if cat == "LEAKAGE ADJ":
                mpct = pct_pattern.search(memo)
                if mpct:
                    pct = int(mpct.group(1))
                    if pct > 50:
                        exc("40", "LEAKAGE_APPROVAL", acct_id, f"{pct} PCT {amt_raw} {memo} by {entered_by}")

            if cat == "LEAK" and -amt > usage_chg_by_id[acct_id] / 2:
                exc("40", "LEAK_CAP", acct_id, f"credit {awk_conv(-amt)} reduced to half the usage charge {usage_chg_str_by_id[acct_id]}")
                amt = -(usage_chg_by_id[acct_id] / 2)

            # Step 40 writes out %.2f to intermediate file WORK/adj
            amt = float(f"{amt:.2f}")

            if acct_id not in posted_adjs:
                posted_adjs[acct_id] = []
                adj_total[acct_id] = 0.0
            seq = len(posted_adjs[acct_id]) + 1
            posted_adjs[acct_id].append({
                "seq": seq,
                "gl": gl_map[cat],
                "cat": cat,
                "amt": amt,
                "memo": memo,
            })
            adj_total[acct_id] += amt

    # 50. holds.psv & balance aging / late notices
    # acct_id|hold_code|hold_until
    holds = {}
    with open(os.path.join(in_dir, "holds.psv"), "r", encoding="utf-8") as f:
        header = f.readline()
        for line in f:
            line = line.rstrip("\r\n")
            if not line:
                continue
            parts = line.split("|")
            holds[parts[0]] = {
                "hold_code": parts[1],
                "hold_until": parts[2],
            }

    run_t = day_start(run_date)
    shutoff = add_days(run_date, 15)
    GRACE = 10
    MIN_BAL = 5.0
    FEE_PCT = 0.015
    MIN_FEE = 5.0

    late_notices_lines = []
    aging_by_id = {}
    aging_by_route_bucket = {}  # (route, bucket) -> sum(bal)

    # Process accounts in accounts.psv order
    with open(os.path.join(in_dir, "accounts.psv"), "r", encoding="utf-8") as f:
        header = f.readline()
        for line in f:
            line = line.rstrip("\r\n")
            if not line:
                continue
            parts = line.split("|")
            acct_id = parts[0]
            name = parts[1]
            route = parts[3]
            bal_str = parts[7]
            bal_date = parts[8]

            bal = float(bal_str)
            if bal == 0:
                continue

            due = add_days(bal_date, 21)
            past = int((run_t - day_start(due)) / 86400)
            bucket = int(past / 30)
            if bucket > 3:
                bucket = 3

            if past < 0 and past >= -14 and bal >= 1000:
                exc("50", "DUE_SOON", acct_id, f"balance {bal_str} due {due} in {-past} days, late fee would be {awk_conv(bal * FEE_PCT)}")

            fee = 0.0
            if past > GRACE and bal >= MIN_BAL:
                h = holds.get(acct_id)
                if h and (h["hold_until"] == "" or h["hold_until"] >= run_date):
                    exc("50", "LATE_HELD", acct_id, f"{h['hold_code']} hold, {past} days past due")
                else:
                    fee = bal * FEE_PCT
                    if fee < MIN_FEE:
                        fee = MIN_FEE
                    fee = float(f"{fee:.2f}")
                    late_notices_lines.append(f"{acct_id}|{name}|{route}|{bal:.2f}|{due}|{past}|{fee:.2f}|{shutoff}\n")

            aging_by_id[acct_id] = {
                "route": route,
                "bucket": bucket,
                "bal": bal,
                "fee": fee,
                "due": due,
            }
            aging_by_route_bucket[(route, bucket)] = aging_by_route_bucket.get((route, bucket), 0.0) + bal

    # Write late_notices.psv
    with open(os.path.join(out_dir, "late_notices.psv"), "w", encoding="utf-8") as f:
        f.write("acct_id|name|route|bal_fwd|due_date|days_past|late_fee|shutoff_date\n")
        for l in late_notices_lines:
            f.write(l)

    # 60. statements and bills
    # Mail sort order: route \034 acct_id string ascending
    terms = {"R": 21, "C": 30, "I": 15}
    RULE = "=" * 80
    STUB_TEMPLATE = "RETURN WITH PAYMENT  ACCT @ACCT@  @NAME@  DUE @DUE@  PAY @AMT@"

    rated_sorted = sorted(rated, key=lambda r: f"{r['route']}\x1c{r['acct_id']}")

    bills_lines = []
    bills_records = []
    statements_lines = []

    for r in rated_sorted:
        acct_id = r["acct_id"]
        nm = r["name"]
        owing = (acct_id in aging_by_id)
        bal_val = aging_by_id[acct_id]["bal"] if owing else 0.0
        fee_val = aging_by_id[acct_id]["fee"] if owing else 0.0
        bal_due_str = aging_by_id[acct_id]["due"] if owing else ""

        adj_tot = adj_total.get(acct_id, 0.0)
        current_chg = float(r["current_str"])
        total = current_chg + adj_tot + bal_val + fee_val
        due = add_days(run_date, terms[r["class"]])

        # bills.psv line:
        bill_line = f"{acct_id}|{ascii_upper(nm)}|{r['route']}|{r['class']}|{r['read_type']}|{r['read_date']}|{r['days']}|{r['usage']}|{r['base_str']}|{r['usage_chg_str']}|{adj_tot:.2f}|{bal_val:.2f}|{fee_val:.2f}|{total:.2f}|{due}|{r['service_addr']}\n"
        bills_lines.append(bill_line)

        bills_records.append({
            "acct_id": acct_id,
            "route": r["route"],
            "usage": r["usage"],
            "base": float(r["base_str"]),
            "usage_chg": float(r["usage_chg_str"]),
            "adjustments": float(f"{adj_tot:.2f}"),
            "late_fee": float(f"{fee_val:.2f}"),
            "total_due": float(f"{total:.2f}"),
        })

        if len(nm.encode("utf-8")) > 24:
            exc("60", "NAME_TRUNC", acct_id, nm)

        # Statement block
        statements_lines.append((RULE + "\n").encode("utf-8"))
        l2 = f"{'HARBOR VALLEY WATER':<40}{'STATEMENT DATE ' + run_date:>40}\n"
        statements_lines.append(l2.encode("utf-8"))

        # Account line with %-24.24s under LC_ALL=C
        acct_part = f"ACCOUNT {acct_id:<9} ".encode("utf-8")
        nm_part = format_name_24(nm)
        route_class_part = f"  ROUTE {r['route']:<6} CLASS {r['class']}\n".encode("utf-8")
        statements_lines.append(acct_part + nm_part + route_class_part)

        l4 = f"SERVICE {r['service_addr'][:40]:<40}  METER {r['meter_size']} IN\n"
        statements_lines.append(l4.encode("utf-8"))

        est_str = " ESTIMATED" if r["read_type"] == "E" else ""
        l5 = f"PERIOD  {r['prev_date']} TO {r['read_date']} {r['days']:3d} DAYS  READ {r['reading']} PREV {r['prev_reading']}{est_str}\n"
        statements_lines.append(l5.encode("utf-8"))

        if r["read_type"] == "R":
            statements_lines.append(b"        ** REBILL - REPLACES THE BILL ISSUED FOR THIS PERIOD **\n")

        l7 = f"USAGE   {r['usage']} CCF\n"
        statements_lines.append(l7.encode("utf-8"))

        def money_line(label: str, amount: float) -> bytes:
            return f"  {label:<56}{amount:12.2f}\n".encode("utf-8")

        statements_lines.append(money_line(f"BASE CHARGE {r['meter_size']} IN METER", r["base"]))
        statements_lines.append(money_line("WATER USAGE", r["usage_chg"]))

        if acct_id in posted_adjs:
            for adj in posted_adjs[acct_id]:
                adj_l = f"  {adj['memo'][:44]:<44} GL {adj['gl']:<8}{adj['amt']:12.2f}\n"
                statements_lines.append(adj_l.encode("utf-8"))

        if owing:
            statements_lines.append(money_line(f"BALANCE FORWARD, DUE {bal_due_str}", bal_val))
            if fee_val > 0:
                statements_lines.append(money_line("LATE FEE", fee_val))

        statements_lines.append(money_line("TOTAL AMOUNT DUE", total))

        if total <= 0:
            statements_lines.append(b"  CREDIT BALANCE - NO PAYMENT DUE\n")
        elif r["autopay"] == "Y":
            statements_lines.append(f"  AUTOPAY: {total:.2f} WILL BE DRAFTED ON {due}\n".encode("utf-8"))
        else:
            stub = STUB_TEMPLATE
            acct_mask = "XXXX" + acct_id[-4:]
            name_sub = ascii_upper(nm).replace("&", "@NAME@")
            stub = stub.replace("@ACCT@", acct_mask)
            stub = stub.replace("@NAME@", name_sub)
            stub = stub.replace("@DUE@", due)
            stub = stub.replace("@AMT@", f"{total:.2f}")
            statements_lines.append((stub + "\n").encode("utf-8"))

    if rated_sorted:
        statements_lines.append((RULE + "\n").encode("utf-8"))

    # Write bills.psv
    with open(os.path.join(out_dir, "bills.psv"), "w", encoding="utf-8") as f:
        f.write("acct_id|name|route|class|read_type|read_date|days|usage|base|usage_chg|adjustments|bal_fwd|late_fee|total_due|due_date|service_addr\n")
        for l in bills_lines:
            f.write(l)

    # Write statements.txt (binary)
    with open(os.path.join(out_dir, "statements.txt"), "wb") as f:
        for b in statements_lines:
            f.write(b)

    # 70. route_summary.psv
    # route|bills|usage_ccf|billed|adjustments|late_notices|aged_current|aged_30|aged_60|aged_90
    route_nbill = {}
    route_ccf = {}
    route_billed = {}
    route_adj = {}
    for b in bills_records:
        rt = b["route"]
        route_nbill[rt] = route_nbill.get(rt, 0) + 1
        route_ccf[rt] = route_ccf.get(rt, 0) + b["usage"]
        route_billed[rt] = route_billed.get(rt, 0.0) + b["total_due"]
        route_adj[rt] = route_adj.get(rt, 0.0) + b["adjustments"]

    route_late = {}
    for l in late_notices_lines:
        parts = l.rstrip("\r\n").split("|")
        rt = parts[2]
        route_late[rt] = route_late.get(rt, 0) + 1

    summary_lines = []
    t_bills = 0
    t_ccf = 0
    t_billed = 0.0
    t_adj = 0.0
    t_late = 0
    t_aged = [0.0, 0.0, 0.0, 0.0]

    for rt in sorted(route_nbill.keys()):
        nb = route_nbill[rt]
        cc = route_ccf[rt]
        bd = route_billed[rt]
        ad = route_adj[rt]
        lt = route_late.get(rt, "")

        a0 = aging_by_route_bucket.get((rt, 0), 0.0)
        a1 = aging_by_route_bucket.get((rt, 1), 0.0)
        a2 = aging_by_route_bucket.get((rt, 2), 0.0)
        a3 = aging_by_route_bucket.get((rt, 3), 0.0)

        summary_lines.append(f"{rt}|{nb}|{cc}|{awk_conv(bd)}|{awk_conv(ad)}|{lt}|{a0:.2f}|{a1:.2f}|{a2:.2f}|{a3:.2f}\n")

        t_bills += nb
        t_ccf += cc
        t_billed += bd
        t_adj += ad
        if lt != "":
            t_late += lt
        t_aged[0] += a0
        t_aged[1] += a1
        t_aged[2] += a2
        t_aged[3] += a3

    total_summary_line = f"TOTAL|{t_bills}|{t_ccf}|{awk_conv(t_billed)}|{awk_conv(t_adj)}|{t_late}|{t_aged[0]:.2f}|{t_aged[1]:.2f}|{t_aged[2]:.2f}|{t_aged[3]:.2f}\n"

    with open(os.path.join(out_dir, "route_summary.psv"), "w", encoding="utf-8") as f:
        f.write("route|bills|usage_ccf|billed|adjustments|late_notices|aged_current|aged_30|aged_60|aged_90\n")
        for l in summary_lines:
            f.write(l)
        f.write(total_summary_line)

    # 80. exceptions.psv & run_log.txt
    with open(os.path.join(out_dir, "exceptions.psv"), "w", encoding="utf-8") as f:
        f.write("step|code|acct_id|detail\n")
        for step, code, acct_id, detail in exc_list:
            f.write(f"{step}|{code}|{acct_id}|{detail}\n")

    # Stats for run_log.txt
    exc_counts = {}
    for step, code, acct_id, detail in exc_list:
        exc_counts[code] = exc_counts.get(code, 0) + 1

    tot_base = sum(b["base"] for b in bills_records)
    tot_usage = sum(b["usage_chg"] for b in bills_records)
    tot_adjust = sum(b["adjustments"] for b in bills_records)
    tot_fees = sum(b["late_fee"] for b in bills_records)
    tot_billed = sum(b["total_due"] for b in bills_records)
    ncredit = sum(1 for b in bills_records if b["total_due"] <= 0)
    nbill = len(bills_records)
    avg_bill = tot_billed / nbill if nbill > 0 else 0.0

    run_log_lines = [
        f"HARBOR VALLEY WATER NIGHTLY BILLING RUN {run_date} BATCH {batch} CYCLE {cycle}\n",
        f"READS RECEIVED {reads_in}\n",
        f"READS ACCEPTED {len(reads_ok)}\n",
        f"READS MATCHED {len(joined)}\n",
        f"ACCOUNTS ON FILE {len(accounts)}\n",
        f"BILLS PRODUCED {nbill}\n",
        f"CREDIT BILLS {ncredit}\n",
        f"LATE NOTICES {len(late_notices_lines)}\n",
        f"BASE CHARGES {awk_ofmt(tot_base)}\n",
        f"USAGE CHARGES {awk_ofmt(tot_usage)}\n",
        f"ADJUSTMENTS {awk_ofmt(tot_adjust)}\n",
        f"LATE FEES {awk_ofmt(tot_fees)}\n",
        f"TOTAL BILLED {awk_ofmt(tot_billed)}\n",
        f"AVERAGE BILL {awk_conv(avg_bill)}\n",
        f"EXCEPTIONS {len(exc_list)}\n",
    ]
    for c in sorted(exc_counts.keys()):
        run_log_lines.append(f"  {c} {exc_counts[c]}\n")

    with open(os.path.join(out_dir, "run_log.txt"), "w", encoding="utf-8") as f:
        for l in run_log_lines:
            f.write(l)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(f"usage: {sys.argv[0]} <in_dir> <out_dir>", file=sys.stderr)
        sys.exit(2)
    run(sys.argv[1], sys.argv[2])
