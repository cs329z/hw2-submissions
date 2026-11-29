#!/usr/bin/env python3
"""
nightly.py -- Harbor Valley Water nightly cycle-billing batch
Port of legacy awk programs to Python 3.12.
"""

import sys
import os
import zoneinfo
from datetime import datetime
from collections import defaultdict, Counter

tz = zoneinfo.ZoneInfo("America/Los_Angeles")


def day_start(d: str) -> int:
    parts = [int(p) for p in d.split("-")]
    dt = datetime(parts[0], parts[1], parts[2], 0, 0, 0, tzinfo=tz)
    return int(dt.timestamp())


def add_days(d: str, n: int) -> str:
    ts = day_start(d) + n * 86400
    dt = datetime.fromtimestamp(ts, tz=tz)
    return dt.strftime("%Y-%m-%d")


def ascii_upper(b: bytes) -> bytes:
    return bytes((c - 32 if 97 <= c <= 122 else c) for c in b)


def fmt_left(b: bytes, width: int) -> bytes:
    trunc = b[:width]
    if len(trunc) < width:
        return trunc + b" " * (width - len(trunc))
    return trunc


def money_line(label_b: bytes, amount: float) -> bytes:
    trunc = label_b[:56]
    if len(trunc) < 56:
        trunc = trunc + b" " * (56 - len(trunc))
    amt_str = f"{amount:12.2f}".encode("ascii")
    return b"  " + trunc + amt_str + b"\n"


def awk_ofmt(val: float) -> str:
    if val == int(val):
        return str(int(val))
    return f"{val:.2f}"


def run_nightly(in_dir: str, out_dir: str):
    # Read run.txt
    run_date = ""
    batch = ""
    cycle = ""
    with open(os.path.join(in_dir, "run.txt"), "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            k, v = line.split("=", 1)
            if k == "run_date":
                run_date = v
            elif k == "batch":
                batch = v
            elif k == "cycle":
                cycle = v

    stats = {}
    exc_10 = []
    exc_20 = []
    exc_30 = []
    exc_40 = []
    exc_50 = []
    exc_60 = []

    # 10_reads
    first_read = {}
    reads_ok = []
    nin = 0
    nok = 0
    with open(os.path.join(in_dir, "reads.psv"), "r", encoding="utf-8") as f:
        f.readline()  # header
        for line in f:
            line = line.rstrip("\n")
            if not line:
                continue
            nin += 1
            parts = line.split("|")
            acct_id, read_date_str, prev_date_str, reading_str, prev_reading_str, read_type = parts

            if acct_id in first_read:
                exc_10.append(f"10|DUP_READ|{acct_id}|read of {read_date_str} ignored, already have {first_read[acct_id]}")
                continue
            first_read[acct_id] = read_date_str

            if read_type not in ("A", "E", "R"):
                exc_10.append(f"10|BAD_TYPE|{acct_id}|read type '{read_type}'")
                continue

            days = int((day_start(read_date_str) - day_start(prev_date_str)) / 86400)
            if days < 1 or days > 62:
                exc_10.append(f"10|BAD_PERIOD|{acct_id}|{prev_date_str} to {read_date_str}")
                continue

            cur = int(reading_str)
            prev = int(prev_reading_str)
            if cur < prev:
                usage = cur + (10 ** len(prev_reading_str)) - prev
                exc_10.append(f"10|ROLLOVER|{acct_id}|{len(prev_reading_str)}-digit register {prev_reading_str} -> {reading_str}")
            else:
                usage = cur - prev

            if usage == 0:
                exc_10.append(f"10|ZERO_USE|{acct_id}|no consumption {prev_date_str} to {read_date_str}")

            nok += 1
            reads_ok.append({
                "acct_id": acct_id,
                "read_date": read_date_str,
                "prev_date": prev_date_str,
                "days": days,
                "usage": usage,
                "read_type": read_type,
                "reading": reading_str,
                "prev_reading": prev_reading_str
            })

    stats["reads_in"] = nin
    stats["reads_ok"] = nok

    # 20_accounts
    acct_name = {}
    acct_class = {}
    acct_route = {}
    acct_addr = {}
    acct_msize = {}
    acct_autopay = {}
    acct_bal_fwd = {}
    acct_bal_date = {}

    with open(os.path.join(in_dir, "accounts.psv"), "r", encoding="utf-8") as f:
        f.readline()  # header
        for line in f:
            line = line.rstrip("\n")
            if not line:
                continue
            parts = line.split("|")
            aid, name, cls, route, addr, msize, autopay, bal_fwd, bal_date = parts
            acct_name[aid] = name
            acct_class[aid] = cls
            acct_route[aid] = route
            acct_addr[aid] = addr
            acct_msize[aid] = msize
            acct_autopay[aid] = autopay
            acct_bal_fwd[aid] = bal_fwd
            acct_bal_date[aid] = bal_date

    joined = []
    have_read = set()
    nmatch = 0
    for r in reads_ok:
        aid = r["acct_id"]
        if aid not in acct_name:
            # Replicating gawk quirk where name[id] == "" creates empty entry in name and route
            acct_name[aid] = ""
            acct_route[aid] = ""
            exc_20.append(f"20|UNKNOWN_ACCT|{aid}|read of {r['read_date']} for an account not in the master extract")
            continue
        if acct_name[aid] == "":
            exc_20.append(f"20|UNKNOWN_ACCT|{aid}|read of {r['read_date']} for an account not in the master extract")
            continue
        have_read.add(aid)

        if r["read_type"] == "E" and acct_class[aid] == "I":
            exc_20.append(f"20|EST_INDUSTRIAL|{aid}|estimated read on an industrial meter")

        rec = {
            "acct_id": aid,
            "name": acct_name[aid],
            "class": acct_class[aid],
            "route": acct_route[aid],
            "service_addr": acct_addr[aid],
            "meter_size": acct_msize[aid],
            "autopay": acct_autopay[aid],
            "read_date": r["read_date"],
            "prev_date": r["prev_date"],
            "days": r["days"],
            "usage": r["usage"],
            "read_type": r["read_type"],
            "reading": r["reading"],
            "prev_reading": r["prev_reading"]
        }
        joined.append(rec)
        nmatch += 1

    stats["reads_matched"] = nmatch
    stats["accounts_on_file"] = len(acct_name)

    for aid in sorted(acct_name.keys()):
        if aid not in have_read:
            exc_20.append(f"20|NO_READ|{aid}|cycle {cycle} route {acct_route[aid]} no read for {acct_name[aid]}")

    # 30_rate
    service = {}
    upto = {}
    price = {}
    nblock = defaultdict(int)
    review = {}

    with open(os.path.join(in_dir, "rates.psv"), "r", encoding="utf-8") as f:
        f.readline()  # header
        for line in f:
            line = line.rstrip("\n")
            if not line:
                continue
            kind, code, tier, upto_val, amt = line.split("|")
            if kind == "BASE":
                service[code] = float(amt)
            elif kind == "TIER":
                tier_idx = int(tier)
                upto[(code, tier_idx)] = float(upto_val)
                price[(code, tier_idx)] = float(amt)
                if tier_idx > nblock[code]:
                    nblock[code] = tier_idx
            elif kind == "REVIEW":
                review[code] = amt  # keep as raw string

    rated = []
    for r in joined:
        aid = r["acct_id"]
        cls = r["class"]
        size = r["meter_size"]
        days = r["days"]
        usage = r["usage"]

        base = service[size] * days / 30.0
        charge = 0.0
        billed = 0.0
        for b in range(1, nblock[cls] + 1):
            if usage <= billed:
                break
            top = upto[(cls, b)] * days / 30.0
            q = (usage if usage < top else top) - billed
            charge += q * price[(cls, b)]
            billed += q

        avg = usage / days
        rev_val = review.get(cls, "")
        if rev_val == "":
            is_high = True
        else:
            is_high = (avg > float(rev_val))

        if is_high:
            exc_30.append(f"30|HIGH_USE|{aid}|AVG {avg:.6g} CCF/DAY, REVIEW LEVEL {rev_val}")

        base_str = f"{base:.2f}"
        charge_str = f"{charge:.2f}"
        curr_str = f"{base + charge:.2f}"
        r_copy = dict(r)
        r_copy["base"] = base_str
        r_copy["usage_chg"] = charge_str
        r_copy["current"] = curr_str
        rated.append(r_copy)

    # 40_adjust
    gl = {
        "LEAK": "4410",
        "LEAKAGE ADJ": "4415",
        "WAIVE": "4420",
        "METER SWAP": "4430",
        "ADJ": "4400"
    }
    review_limit = 500

    usage_chg_map = {}
    for r in rated:
        usage_chg_map[r["acct_id"]] = float(r["usage_chg"])

    adj_by_acct = defaultdict(list)
    seq = defaultdict(int)

    with open(os.path.join(in_dir, "adjustments.psv"), "r", encoding="utf-8") as f:
        f.readline()  # header
        for line in f:
            line = line.rstrip("\n")
            if not line:
                continue
            parts = line.split("|")
            aid, amt_raw, memo, entered_by = parts

            if aid not in usage_chg_map:
                exc_40.append(f"40|ADJ_NO_BILL|{aid}|not billed tonight, memo {amt_raw} {memo}")
                continue

            is_cr = amt_raw.endswith("CR")
            num_part = amt_raw[:-2] if is_cr else amt_raw
            amt_num = float(num_part)
            if is_cr:
                amt_num = -amt_num

            # voided check in awk: $2 == 0
            if not is_cr and amt_num == 0:
                continue

            # large adj check in awk: $2 > review_limit
            is_large = False
            if is_cr:
                is_large = (amt_raw > "500")
            else:
                is_large = (amt_num > review_limit)
            if is_large:
                exc_40.append(f"40|LARGE_ADJ|{aid}|{amt_raw} {memo} by {entered_by}")

            cat = "ADJ"
            cand_matches = []
            for kw in ["LEAKAGE ADJ", "LEAK", "WAIVE", "METER SWAP", "ADJ"]:
                pos = memo.find(kw)
                if pos != -1:
                    cand_matches.append((pos, -len(kw), kw))
            if cand_matches:
                cand_matches.sort()
                cat = cand_matches[0][2]

            import re
            m = re.search(r'([0-9]+)\s+PCT', memo)
            if cat == "LEAKAGE ADJ" and m:
                pct_str = m.group(1)
                if pct_str > "50":
                    exc_40.append(f"40|LEAKAGE_APPROVAL|{aid}|{pct_str} PCT {amt_raw} {memo} by {entered_by}")

            if cat == "LEAK" and -amt_num > usage_chg_map[aid] / 2:
                reduced_credit = usage_chg_map[aid] / 2
                exc_40.append(f"40|LEAK_CAP|{aid}|credit {-amt_num:.6g} reduced to half the usage charge {usage_chg_map[aid]:.2f}")
                amt_num = -reduced_credit

            seq[aid] += 1
            n = seq[aid]
            amt_formatted = f"{amt_num:.2f}"
            adj_by_acct[aid].append({
                "seq": n,
                "gl_code": gl[cat],
                "category": cat,
                "amount": float(amt_formatted),
                "memo": memo
            })

    # 50_due
    GRACE = 10
    MIN_BAL = 5.0
    FEE_PCT = 0.015
    MIN_FEE = 5.0

    run_t = day_start(run_date)
    shutoff = add_days(run_date, 15)

    holds = {}
    holds_until = {}
    with open(os.path.join(in_dir, "holds.psv"), "r", encoding="utf-8") as f:
        f.readline()  # header
        for line in f:
            line = line.rstrip("\n")
            if not line:
                continue
            aid, h_code, h_until = line.split("|")
            holds[aid] = h_code
            holds_until[aid] = h_until

    aging_map = {}
    late_notices = []
    nlate = 0

    with open(os.path.join(in_dir, "accounts.psv"), "r", encoding="utf-8") as f:
        f.readline()  # header
        for line in f:
            line = line.rstrip("\n")
            if not line:
                continue
            parts = line.split("|")
            aid = parts[0]
            name = parts[1]
            route = parts[3]
            bal_str = parts[7]
            bal_date_str = parts[8]

            bal = float(bal_str)
            if bal == 0:
                continue

            due = add_days(bal_date_str, 21)
            past = int((run_t - day_start(due)) / 86400)
            bucket = int(past / 30)
            if bucket > 3:
                bucket = 3

            if past < 0 and past >= -14 and bal >= 1000:
                exc_50.append(f"50|DUE_SOON|{aid}|balance {bal_str} due {due} in {-past} days, late fee would be {bal * FEE_PCT:.6g}")

            fee = 0.0
            if past > GRACE and bal >= MIN_BAL:
                if aid in holds and (holds_until[aid] == "" or holds_until[aid] >= run_date):
                    exc_50.append(f"50|LATE_HELD|{aid}|{holds[aid]} hold, {past} days past due")
                else:
                    fee = bal * FEE_PCT
                    if fee < MIN_FEE:
                        fee = MIN_FEE
                    late_notices.append({
                        "acct_id": aid,
                        "name": name,
                        "route": route,
                        "bal_fwd": f"{bal:.2f}",
                        "due_date": due,
                        "days_past": past,
                        "late_fee": f"{fee:.2f}",
                        "shutoff_date": shutoff
                    })
                    nlate += 1

            aging_map[aid] = {
                "route": route,
                "bucket": bucket,
                "bal_fwd": bal,
                "late_fee": fee,
                "due_date": due
            }

    stats["late_notices"] = nlate

    # Write late_notices.psv
    with open(os.path.join(out_dir, "late_notices.psv"), "w", encoding="utf-8", newline="\n") as f:
        f.write("acct_id|name|route|bal_fwd|due_date|days_past|late_fee|shutoff_date\n")
        for ln in late_notices:
            f.write(f"{ln['acct_id']}|{ln['name']}|{ln['route']}|{ln['bal_fwd']}|{ln['due_date']}|{ln['days_past']}|{ln['late_fee']}|{ln['shutoff_date']}\n")

    # 60_statements
    terms = {"R": 21, "C": 30, "I": 15}
    RULE = "=" * 80 + "\n"
    STUB_TPL = "RETURN WITH PAYMENT  ACCT @ACCT@  @NAME@  DUE @DUE@  PAY @AMT@"

    bills_dict = {}
    for r in rated:
        k = (r["route"], r["acct_id"])
        bills_dict[k] = r

    # Sort keys byte-order
    sorted_bill_keys = sorted(bills_dict.keys(), key=lambda p: (p[0] + chr(28) + p[1]).encode("latin1"))

    bills_lines = []
    bills_records = []
    stmt_blocks = []

    for k in sorted_bill_keys:
        f = bills_dict[k]
        aid = f["acct_id"]
        nm_bytes = f["name"].encode("utf-8")
        owing = (aid in aging_map)

        bal_num = float(f"{aging_map[aid]['bal_fwd']:.2f}") if owing else 0.0
        fee_num = float(f"{aging_map[aid]['late_fee']:.2f}") if owing else 0.0
        bal_due_str = aging_map[aid]["due_date"] if owing else ""

        adjs = adj_by_acct.get(aid, [])
        adj_total_num = sum(a["amount"] for a in adjs)

        current_total = float(f["current"])
        total_num = current_total + adj_total_num + bal_num + fee_num
        due_str = add_days(run_date, terms[f["class"]])

        upper_nm_bytes = ascii_upper(nm_bytes)

        bill_line = (
            f"{aid}|{upper_nm_bytes.decode('latin1')}|{f['route']}|{f['class']}|"
            f"{f['read_type']}|{f['read_date']}|{f['days']}|{f['usage']}|"
            f"{f['base']}|{f['usage_chg']}|{adj_total_num:.2f}|{bal_num:.2f}|"
            f"{fee_num:.2f}|{total_num:.2f}|{due_str}|{f['service_addr']}\n"
        )
        bills_lines.append(bill_line.encode("latin1"))
        bills_records.append({
            "acct_id": aid,
            "name": upper_nm_bytes.decode("latin1"),
            "route": f["route"],
            "class": f["class"],
            "read_type": f["read_type"],
            "read_date": f["read_date"],
            "days": f["days"],
            "usage": f["usage"],
            "base": float(f["base"]),
            "usage_chg": float(f["usage_chg"]),
            "adjustments": float(f"{adj_total_num:.2f}"),
            "bal_fwd": bal_num,
            "late_fee": fee_num,
            "total_due": float(f"{total_num:.2f}"),
            "due_date": due_str,
            "service_addr": f["service_addr"]
        })

        if len(nm_bytes) > 24:
            exc_60.append(f"60|NAME_TRUNC|{aid}|{f['name']}")

        # Statement block
        blk = bytearray()
        blk += RULE.encode("ascii")
        blk += b"%-40s%40s\n" % (b"HARBOR VALLEY WATER", f"STATEMENT DATE {run_date}".encode("ascii"))
        nm_24 = fmt_left(nm_bytes, 24)
        blk += b"ACCOUNT %-9s " % aid.encode("ascii") + nm_24 + b"  ROUTE %-6s CLASS %s\n" % (f["route"].encode("ascii"), f["class"].encode("ascii"))
        addr_40 = fmt_left(f["service_addr"].encode("utf-8"), 40)
        blk += b"SERVICE " + addr_40 + b"  METER %s IN\n" % f["meter_size"].encode("ascii")
        est_tag = b" ESTIMATED" if f["read_type"] == "E" else b""
        blk += b"PERIOD  %s TO %s %3d DAYS  READ %s PREV %s%s\n" % (
            f["prev_date"].encode("ascii"),
            f["read_date"].encode("ascii"),
            f["days"],
            f["reading"].encode("ascii"),
            f["prev_reading"].encode("ascii"),
            est_tag
        )
        if f["read_type"] == "R":
            blk += b"        ** REBILL - REPLACES THE BILL ISSUED FOR THIS PERIOD **\n"
        blk += b"USAGE   %d CCF\n" % f["usage"]

        blk += money_line(f"BASE CHARGE {f['meter_size']} IN METER".encode("ascii"), float(f["base"]))
        blk += money_line(b"WATER USAGE", float(f["usage_chg"]))

        for a in adjs:
            memo_44 = fmt_left(a["memo"].encode("utf-8"), 44)
            gl_8 = fmt_left(a["gl_code"].encode("ascii"), 8)
            amt_s = f"{a['amount']:12.2f}".encode("ascii")
            blk += b"  " + memo_44 + b" GL " + gl_8 + amt_s + b"\n"

        if owing:
            blk += money_line(f"BALANCE FORWARD, DUE {bal_due_str}".encode("ascii"), bal_num)
            if fee_num > 0:
                blk += money_line(b"LATE FEE", fee_num)

        blk += money_line(b"TOTAL AMOUNT DUE", total_num)

        if total_num <= 0:
            blk += b"  CREDIT BALANCE - NO PAYMENT DUE\n"
        elif f["autopay"] == "Y":
            blk += f"  AUTOPAY: {total_num:.2f} WILL BE DRAFTED ON {due_str}\n".encode("ascii")
        else:
            # Stub
            start_idx = max(0, len(aid) - 4)
            acct_sub = aid[start_idx:]
            stub_bytes = STUB_TPL.encode("ascii")
            stub_bytes = stub_bytes.replace(b"@ACCT@", b"XXXX" + acct_sub.encode("ascii"))
            name_replacement = upper_nm_bytes.replace(b"&", b"@NAME@")
            stub_bytes = stub_bytes.replace(b"@NAME@", name_replacement)
            stub_bytes = stub_bytes.replace(b"@DUE@", due_str.encode("ascii"))
            stub_bytes = stub_bytes.replace(b"@AMT@", f"{total_num:.2f}".encode("ascii"))
            blk += stub_bytes + b"\n"

        stmt_blocks.append(bytes(blk))

    # Write bills.psv
    with open(os.path.join(out_dir, "bills.psv"), "wb") as f:
        f.write(b"acct_id|name|route|class|read_type|read_date|days|usage|base|usage_chg|adjustments|bal_fwd|late_fee|total_due|due_date|service_addr\n")
        for b_line in bills_lines:
            f.write(b_line)

    # Write statements.txt
    with open(os.path.join(out_dir, "statements.txt"), "wb") as f:
        for blk in stmt_blocks:
            f.write(blk)
        f.write(RULE.encode("ascii"))

    # 70_summary
    r_nbill = defaultdict(int)
    r_ccf = defaultdict(int)
    r_billed = defaultdict(float)
    r_adj = defaultdict(float)
    r_late = {}
    r_aged = defaultdict(float)

    for b in bills_records:
        r = b["route"]
        r_nbill[r] += 1
        r_ccf[r] += b["usage"]
        r_billed[r] += b["total_due"]
        r_adj[r] += b["adjustments"]

    for aid, ag in aging_map.items():
        r = ag["route"]
        b = ag["bucket"]
        r_aged[(r, b)] += ag["bal_fwd"]

    for ln in late_notices:
        r_late[ln["route"]] = r_late.get(ln["route"], 0) + 1

    summary_lines = ["route|bills|usage_ccf|billed|adjustments|late_notices|aged_current|aged_30|aged_60|aged_90"]
    t_bills = 0
    t_ccf = 0
    t_billed = 0.0
    t_adj = 0.0
    t_late = 0
    t_aged = [0.0] * 4

    for r in sorted(r_nbill.keys()):
        t_bills += r_nbill[r]
        t_ccf += r_ccf[r]
        t_billed += r_billed[r]
        t_adj += r_adj[r]
        t_late += r_late.get(r, 0)
        for b in range(4):
            t_aged[b] += r_aged[(r, b)]
        late_val = str(r_late[r]) if r in r_late else ""
        row = [
            r,
            str(r_nbill[r]),
            str(r_ccf[r]),
            f"{r_billed[r]:.6g}",
            f"{r_adj[r]:.6g}",
            late_val,
            f"{r_aged[(r, 0)]:.2f}",
            f"{r_aged[(r, 1)]:.2f}",
            f"{r_aged[(r, 2)]:.2f}",
            f"{r_aged[(r, 3)]:.2f}"
        ]
        summary_lines.append("|".join(row))

    row = [
        "TOTAL",
        str(t_bills),
        str(t_ccf),
        f"{t_billed:.6g}",
        f"{t_adj:.6g}",
        str(t_late),
        f"{t_aged[0]:.2f}",
        f"{t_aged[1]:.2f}",
        f"{t_aged[2]:.2f}",
        f"{t_aged[3]:.2f}"
    ]
    summary_lines.append("|".join(row))

    with open(os.path.join(out_dir, "route_summary.psv"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(summary_lines) + "\n")

    # 80_runlog
    all_exc = []
    all_exc.extend(exc_10)
    all_exc.extend(exc_20)
    all_exc.extend(exc_30)
    all_exc.extend(exc_40)
    all_exc.extend(exc_50)
    all_exc.extend(exc_60)

    with open(os.path.join(out_dir, "exceptions.psv"), "w", encoding="utf-8", newline="\n") as f:
        f.write("step|code|acct_id|detail\n")
        for e in all_exc:
            f.write(e + "\n")

    exc_counts = Counter()
    for e in all_exc:
        p = e.split("|")
        exc_counts[p[1]] += 1

    tot_base = sum(b["base"] for b in bills_records)
    tot_usage = sum(b["usage_chg"] for b in bills_records)
    tot_adj = sum(b["adjustments"] for b in bills_records)
    tot_fees = sum(b["late_fee"] for b in bills_records)
    tot_total = sum(b["total_due"] for b in bills_records)
    n_credit = sum(1 for b in bills_records if b["total_due"] <= 0)

    log_lines = [
        f"HARBOR VALLEY WATER NIGHTLY BILLING RUN {run_date} BATCH {batch} CYCLE {cycle}",
        f"READS RECEIVED {stats['reads_in']}",
        f"READS ACCEPTED {stats['reads_ok']}",
        f"READS MATCHED {stats['reads_matched']}",
        f"ACCOUNTS ON FILE {stats['accounts_on_file']}",
        f"BILLS PRODUCED {len(bills_records)}",
        f"CREDIT BILLS {n_credit}",
        f"LATE NOTICES {stats['late_notices']}",
        f"BASE CHARGES {awk_ofmt(tot_base)}",
        f"USAGE CHARGES {awk_ofmt(tot_usage)}",
        f"ADJUSTMENTS {awk_ofmt(tot_adj)}",
        f"LATE FEES {awk_ofmt(tot_fees)}",
        f"TOTAL BILLED {awk_ofmt(tot_total)}",
        f"AVERAGE BILL {tot_total / len(bills_records):.6g}",
        f"EXCEPTIONS {len(all_exc)}"
    ]
    for c in sorted(exc_counts.keys()):
        log_lines.append(f"  {c} {exc_counts[c]}")

    with open(os.path.join(out_dir, "run_log.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(log_lines) + "\n")


def main():
    if len(sys.argv) != 3:
        print(f"usage: {sys.argv[0]} <in_dir> <out_dir>", file=sys.stderr)
        sys.exit(2)
    in_dir = sys.argv[1]
    out_dir = sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    run_nightly(in_dir, out_dir)


if __name__ == "__main__":
    main()
