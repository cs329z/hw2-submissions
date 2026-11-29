#!/usr/bin/env python3
import sys
import os
import time
import re
from pathlib import Path

# Pin timezone to America/Los_Angeles matching run_nightly.sh
os.environ["TZ"] = "America/Los_Angeles"
time.tzset()

# ASCII uppercase translation table for LC_ALL=C toupper()
_ASCII_TOUPPER = str.maketrans(
    "abcdefghijklmnopqrstuvwxyz",
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
)

def c_toupper(s: str) -> str:
    """Emulate gawk toupper() under LC_ALL=C: only uppercase ASCII a-z."""
    return s.translate(_ASCII_TOUPPER)

def day_start(d: str) -> int:
    """Emulate gawk day_start(): seconds since epoch at local midnight."""
    y, m, day = [int(x) for x in d.split("-")]
    return int(time.mktime((y, m, day, 0, 0, 0, 0, 0, -1)))

def add_days(d: str, n: int) -> str:
    """Emulate gawk add_days(): strftime("%Y-%m-%d", day_start(d) + n * 86400)."""
    sec = day_start(d) + n * 86400
    return time.strftime("%Y-%m-%d", time.localtime(sec))

def posix_match_memo(memo: str) -> str:
    """POSIX leftmost-longest match for memo category."""
    candidates = ["LEAKAGE ADJ", "LEAK", "WAIVE", "METER SWAP", "ADJ"]
    best = None
    for cand in candidates:
        idx = memo.find(cand)
        if idx != -1:
            if best is None or idx < best[0] or (idx == best[0] and len(cand) > len(best[1])):
                best = (idx, cand)
    return best[1] if best else "ADJ"

def run(in_dir: Path, out_dir: Path):
    # 0. Read run.txt
    run_date = ""
    batch = ""
    cycle = ""
    with open(in_dir / "run.txt", "r", encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\r\n")
            if not line:
                continue
            k, _, v = line.partition("=")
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

    stats = {}

    # -------------------------------------------------------------
    # Step 10: Validate reads, compute consumption
    # -------------------------------------------------------------
    nin = 0
    nok = 0
    first_read = {}
    reads_ok = []  # tuples: (id, read_date, prev_date, days, usage, read_type, cur_s, prev_s)

    with open(in_dir / "reads.psv", "r", encoding="utf-8") as f:
        header = next(f, None)
        for line in f:
            line = line.rstrip("\r\n")
            if not line:
                continue
            nin += 1
            fields = line.split("|")
            acct_id = fields[0]
            read_date = fields[1]
            prev_date = fields[2]
            cur_s = fields[3]
            prev_s = fields[4]
            read_type = fields[5]

            if acct_id in first_read:
                exc_10.append(("10", "DUP_READ", acct_id, f"read of {read_date} ignored, already have {first_read[acct_id]}"))
                continue
            first_read[acct_id] = read_date

            if read_type not in ("A", "E", "R"):
                exc_10.append(("10", "BAD_TYPE", acct_id, f"read type '{read_type}'"))
                continue

            days = int((day_start(read_date) - day_start(prev_date)) / 86400)
            if days < 1 or days > 62:
                exc_10.append(("10", "BAD_PERIOD", acct_id, f"{prev_date} to {read_date}"))
                continue

            cur_val = int(cur_s)
            prev_val = int(prev_s)
            if cur_val < prev_val:
                usage = cur_val + (10 ** len(prev_s)) - prev_val
                exc_10.append(("10", "ROLLOVER", acct_id, f"{len(prev_s)}-digit register {prev_s} -> {cur_s}"))
            else:
                usage = cur_val - prev_val

            if usage == 0:
                exc_10.append(("10", "ZERO_USE", acct_id, f"no consumption {prev_date} to {read_date}"))

            nok += 1
            reads_ok.append((acct_id, read_date, prev_date, days, usage, read_type, cur_s, prev_s))

    stats["reads_in"] = nin
    stats["reads_ok"] = nok

    # -------------------------------------------------------------
    # Step 20: Attach account master data
    # -------------------------------------------------------------
    accounts = {}  # id -> dict of account info
    # accounts.psv: acct_id|name|class|route|service_addr|meter_size|autopay|bal_fwd|bal_date
    with open(in_dir / "accounts.psv", "r", encoding="utf-8") as f:
        header = next(f, None)
        for line in f:
            line = line.rstrip("\r\n")
            if not line:
                continue
            fields = line.split("|")
            acct_id = fields[0]
            accounts[acct_id] = {
                "id": acct_id,
                "name": fields[1],
                "class": fields[2],
                "route": fields[3],
                "service_addr": fields[4],
                "meter_size": fields[5],
                "autopay": fields[6],
                "bal_fwd": fields[7],
                "bal_date": fields[8],
            }

    have_read = set()
    nmatch = 0
    joined = []

    for r in reads_ok:
        acct_id = r[0]
        if acct_id not in accounts:
            exc_20.append(("20", "UNKNOWN_ACCT", acct_id, f"read of {r[1]} for an account not in the master extract"))
            # In gawk: name[id] == "" creates entry in name with empty strings
            accounts[acct_id] = {
                "id": acct_id,
                "name": "",
                "class": "",
                "route": "",
                "service_addr": "",
                "meter_size": "",
                "autopay": "",
                "bal_fwd": "",
                "bal_date": "",
            }
            continue

        have_read.add(acct_id)
        acct = accounts[acct_id]

        if r[5] == "E" and acct["class"] == "I":
            exc_20.append(("20", "EST_INDUSTRIAL", acct_id, "estimated read on an industrial meter"))

        # id, name, cls, route, addr, msize, autopay, read_date, prev_date, days, usage, read_type, cur, prev
        joined.append((
            acct_id, acct["name"], acct["class"], acct["route"], acct["service_addr"],
            acct["meter_size"], acct["autopay"], r[1], r[2], r[3], r[4], r[5], r[6], r[7]
        ))
        nmatch += 1

    for acct_id in sorted(accounts.keys()):
        if acct_id not in have_read:
            exc_20.append(("20", "NO_READ", acct_id, f"cycle {cycle} route {accounts[acct_id]['route']} no read for {accounts[acct_id]['name']}"))

    stats["accounts_on_file"] = len(accounts)
    stats["reads_matched"] = nmatch

    # -------------------------------------------------------------
    # Step 30: Price consumption under current tariff
    # -------------------------------------------------------------
    service = {}
    price = {}
    upto = {}
    nblock = {}
    review = {}

    with open(in_dir / "rates.psv", "r", encoding="utf-8") as f:
        header = next(f, None)
        for line in f:
            line = line.rstrip("\r\n")
            if not line:
                continue
            fields = line.split("|")
            kind = fields[0]
            code = fields[1]
            tier_s = fields[2]
            upto_s = fields[3]
            amt_s = fields[4]

            if kind == "BASE":
                service[code] = float(amt_s)
            elif kind == "TIER":
                tier = int(tier_s)
                upto[(code, tier)] = float(upto_s)
                price[(code, tier)] = float(amt_s)
                if tier > nblock.get(code, 0):
                    nblock[code] = tier
            elif kind == "REVIEW":
                review[code] = amt_s

    rated = []
    usage_chg_map = {}  # id -> usage_chg_str
    rated_by_id = {}

    for j in joined:
        acct_id = j[0]
        cls = j[2]
        size = j[5]
        days = j[9]
        usage = j[10]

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
        # gawk review comparison:
        # if review[class] is empty string "", avg > "" evaluates to True in gawk!
        rev_str = review.get(cls, "")
        if rev_str == "":
            is_high = True
        else:
            is_high = avg > float(rev_str)

        if is_high:
            exc_30.append(("30", "HIGH_USE", acct_id, f"AVG {avg:.6g} CCF/DAY, REVIEW LEVEL {rev_str}"))

        base_s = f"{base:.2f}"
        charge_s = f"{charge:.2f}"
        cur_s = f"{(base + charge):.2f}"

        usage_chg_map[acct_id] = charge_s
        rec = list(j) + [base_s, charge_s, cur_s]
        rated.append(rec)
        rated_by_id[acct_id] = rec

    # -------------------------------------------------------------
    # Step 40: Post adjustment memos
    # -------------------------------------------------------------
    gl = {
        "LEAK": "4410",
        "LEAKAGE ADJ": "4415",
        "WAIVE": "4420",
        "METER SWAP": "4430",
        "ADJ": "4400"
    }
    review_limit = 500

    adj_by_acct = {}  # id -> list of (seq, gl, cat, amt_float, memo)
    seq = {}

    with open(in_dir / "adjustments.psv", "r", encoding="utf-8") as f:
        header = next(f, None)
        for line in f:
            line = line.rstrip("\r\n")
            if not line:
                continue
            fields = line.split("|")
            acct_id = fields[0]
            amt_s = fields[1]
            memo = fields[2]
            entered_by = fields[3]

            if acct_id not in usage_chg_map:
                exc_40.append(("40", "ADJ_NO_BILL", acct_id, f"not billed tonight, memo {amt_s} {memo}"))
                continue

            if amt_s.endswith("CR"):
                amt_val = float(amt_s[:-2])
                amt = -amt_val
                # In awk: "0.00CR" == 0 is FALSE!
            else:
                amt = float(amt_s)
                # In awk: $2 == 0 skips numeric zero (voided)
                if amt == 0:
                    continue

            # In awk: if ($2 > review_limit)
            # If $2 ends with "CR", it is string comparison: amt_s > "500"
            # Otherwise numeric comparison: float(amt_s) > 500
            if amt_s.endswith("CR"):
                is_large = amt_s > "500"
            else:
                is_large = float(amt_s) > 500

            if is_large:
                exc_40.append(("40", "LARGE_ADJ", acct_id, f"{amt_s} {memo} by {entered_by}"))

            cat = posix_match_memo(memo)

            if cat == "LEAKAGE ADJ":
                m = re.search(r"([0-9]+) PCT", memo)
                if m:
                    pct_str = m.group(1)
                    # In gawk: pct = substr(...) returns string; string comparison pct > 50
                    # in gawk compares pct > "50", so "100" > "50" is False!
                    if pct_str > "50":
                        exc_40.append(("40", "LEAKAGE_APPROVAL", acct_id, f"{pct_str} PCT {amt_s} {memo} by {entered_by}"))

            u_chg = float(usage_chg_map[acct_id])
            if cat == "LEAK" and -amt > u_chg / 2.0:
                exc_40.append(("40", "LEAK_CAP", acct_id, f"credit {(-amt):.6g} reduced to half the usage charge {usage_chg_map[acct_id]}"))
                amt = -(u_chg / 2.0)

            n = seq.get(acct_id, 0) + 1
            seq[acct_id] = n
            amt_str = f"{amt:.2f}"
            amt_posted = float(amt_str)
            if acct_id not in adj_by_acct:
                adj_by_acct[acct_id] = []
            adj_by_acct[acct_id].append((n, gl[cat], cat, amt_posted, memo))

    # -------------------------------------------------------------
    # Step 50: Aging and late notices
    # -------------------------------------------------------------
    GRACE = 10
    MIN_BAL = 5
    FEE_PCT = 0.015
    MIN_FEE = 5

    run_t = day_start(run_date)
    shutoff = add_days(run_date, 15)

    holds = {}
    hold_untils = {}
    with open(in_dir / "holds.psv", "r", encoding="utf-8") as f:
        header = next(f, None)
        for line in f:
            line = line.rstrip("\r\n")
            if not line:
                continue
            parts = line.split("|")
            holds[parts[0]] = parts[1]
            hold_untils[parts[0]] = parts[2]

    late_notices = []
    nlate = 0
    aging = {}  # id -> {route, bucket, bal, fee, due}

    # Iterate over accounts in order of accounts.psv
    with open(in_dir / "accounts.psv", "r", encoding="utf-8") as f:
        header = next(f, None)
        for line in f:
            line = line.rstrip("\r\n")
            if not line:
                continue
            fields = line.split("|")
            acct_id = fields[0]
            name = fields[1]
            route = fields[3]
            bal_s = fields[7]
            bal = float(bal_s)
            bal_date = fields[8]

            if bal == 0:
                continue

            due = add_days(bal_date, 21)
            past = int((run_t - day_start(due)) / 86400)
            bucket = int(past / 30)
            if bucket > 3:
                bucket = 3

            if past < 0 and past >= -14 and bal >= 1000:
                fee_calc = bal * FEE_PCT
                exc_50.append(("50", "DUE_SOON", acct_id, f"balance {bal_s} due {due} in {-past} days, late fee would be {fee_calc:.6g}"))

            fee = 0.0
            if past > GRACE and bal >= MIN_BAL:
                h_code = holds.get(acct_id)
                h_until = hold_untils.get(acct_id, "")
                if acct_id in holds and (h_until == "" or h_until >= run_date):
                    exc_50.append(("50", "LATE_HELD", acct_id, f"{h_code} hold, {past} days past due"))
                else:
                    fee = bal * FEE_PCT
                    if fee < MIN_FEE:
                        fee = MIN_FEE
                    late_notices.append(f"{acct_id}|{name}|{route}|{bal:.2f}|{due}|{past}|{fee:.2f}|{shutoff}\n")
                    nlate += 1

            aging[acct_id] = {
                "route": route,
                "bucket": bucket,
                "bal": bal,
                "fee": fee,
                "due": due,
            }

    stats["late_notices"] = nlate

    # Write late_notices.psv
    with open(out_dir / "late_notices.psv", "w", encoding="utf-8") as f:
        f.write("acct_id|name|route|bal_fwd|due_date|days_past|late_fee|shutoff_date\n")
        for ln in late_notices:
            f.write(ln)

    # -------------------------------------------------------------
    # Step 60: Bills and statements
    # -------------------------------------------------------------
    terms = {"R": 21, "C": 30, "I": 15}
    RULE = "=" * 80
    STUB_TMPL = "RETURN WITH PAYMENT  ACCT @ACCT@  @NAME@  DUE @DUE@  PAY @AMT@"

    # Keyed for mail sort: bill[route SUBSEP acct_id]
    # In awk: SUBSEP is "\034"
    bill_dict = {}
    for r in rated:
        # r[3] is route, r[0] is id
        bill_dict[(r[3], r[0])] = r

    bills_lines = []
    bills_lines.append("acct_id|name|route|class|read_type|read_date|days|usage|base|usage_chg|adjustments|bal_fwd|late_fee|total_due|due_date|service_addr\n")

    stmt_byte_chunks = []

    def money_line(label: str, amount: float) -> str:
        return f"  {label:<56}{amount:12.2f}\n"

    for key in sorted(bill_dict.keys()):
        f = bill_dict[key]
        acct_id = f[0]
        nm = f[1]
        cls = f[2]
        route = f[3]
        addr = f[4]
        msize = f[5]
        autopay = f[6]
        read_date = f[7]
        prev_date = f[8]
        days = int(f[9])
        usage = int(f[10])
        read_type = f[11]
        cur_reading = f[12]
        prev_reading = f[13]
        base_charge = float(f[14])
        usage_charge = float(f[15])
        current_chg = float(f[16])

        # aging info
        ag = aging.get(acct_id)
        owing = ag is not None
        bal_val = float(f"{ag["bal"]:.2f}") if owing else 0.0
        fee_val = float(f"{ag["fee"]:.2f}") if owing else 0.0
        bal_due_str = ag["due"] if owing else ""

        # adjustments info
        adjs = adj_by_acct.get(acct_id, [])
        adj_total = sum(a[3] for a in adjs)

        total = current_chg + adj_total + bal_val + fee_val
        due = add_days(run_date, terms[cls])

        bills_lines.append(
            f"{acct_id}|{c_toupper(nm)}|{route}|{cls}|{read_type}|{read_date}|{days}|{usage}|"
            f"{base_charge:.2f}|{usage_charge:.2f}|{adj_total:.2f}|{bal_val:.2f}|{fee_val:.2f}|"
            f"{total:.2f}|{due}|{addr}\n"
        )

        nm_bytes = nm.encode("utf-8")
        if len(nm_bytes) > 24:
            exc_60.append(("60", "NAME_TRUNC", acct_id, nm))

        # Statement formatting
        stmt_byte_chunks.append((RULE + "\n").encode("utf-8"))
        stmt_byte_chunks.append(f"{'HARBOR VALLEY WATER':<40}{'STATEMENT DATE ' + run_date:>40}\n".encode("utf-8"))

        # ACCOUNT %-9s %-24.24s  ROUTE %-6s CLASS %s
        b_nm_trunc = nm_bytes[:24].ljust(24, b" ")
        acc_line = (
            b"ACCOUNT " +
            f"{acct_id:<9}".encode("utf-8") +
            b" " +
            b_nm_trunc +
            b"  ROUTE " +
            f"{route:<6}".encode("utf-8") +
            b" CLASS " +
            cls.encode("utf-8") +
            b"\n"
        )
        stmt_byte_chunks.append(acc_line)

        # SERVICE %-40.40s  METER %s IN
        # service_addr is ASCII
        b_addr = addr[:40].ljust(40)
        stmt_byte_chunks.append(f"SERVICE {b_addr}  METER {msize} IN\n".encode("utf-8"))

        # PERIOD  %s TO %s %3d DAYS  READ %s PREV %s%s
        est_banner = " ESTIMATED" if read_type == "E" else ""
        stmt_byte_chunks.append(
            f"PERIOD  {prev_date} TO {read_date} {days:3d} DAYS  READ {cur_reading} PREV {prev_reading}{est_banner}\n".encode("utf-8")
        )

        if read_type == "R":
            stmt_byte_chunks.append(b"        ** REBILL - REPLACES THE BILL ISSUED FOR THIS PERIOD **\n")

        stmt_byte_chunks.append(f"USAGE   {usage} CCF\n".encode("utf-8"))

        s_money = ""
        s_money += money_line(f"BASE CHARGE {msize} IN METER", base_charge)
        s_money += money_line("WATER USAGE", usage_charge)
        for _, adj_gl, _, adj_amt, adj_memo in adjs:
            s_money += f"  {adj_memo[:44]:<44} GL {adj_gl:<8}{adj_amt:12.2f}\n"
        if owing:
            s_money += money_line(f"BALANCE FORWARD, DUE {bal_due_str}", bal_val)
            if fee_val > 0:
                s_money += money_line("LATE FEE", fee_val)
        s_money += money_line("TOTAL AMOUNT DUE", total)
        stmt_byte_chunks.append(s_money.encode("utf-8"))

        if total <= 0:
            stmt_byte_chunks.append(b"  CREDIT BALANCE - NO PAYMENT DUE\n")
        elif autopay == "Y":
            stmt_byte_chunks.append(f"  AUTOPAY: {total:.2f} WILL BE DRAFTED ON {due}\n".encode("utf-8"))
        else:
            stub = STUB_TMPL
            stub = stub.replace("@ACCT@", "XXXX" + acct_id[-4:])
            # In gawk: gsub(/@NAME@/, toupper(nm), stub) replaces & with @NAME@
            nm_upper = c_toupper(nm).replace("&", "@NAME@")
            stub = stub.replace("@NAME@", nm_upper)
            stub = stub.replace("@DUE@", due)
            stub = stub.replace("@AMT@", f"{total:.2f}")
            stmt_byte_chunks.append((stub + "\n").encode("utf-8"))

    stmt_byte_chunks.append((RULE + "\n").encode("utf-8"))

    # Write bills.psv
    with open(out_dir / "bills.psv", "w", encoding="utf-8") as f:
        for b_line in bills_lines:
            f.write(b_line)

    # Write statements.txt
    with open(out_dir / "statements.txt", "wb") as f:
        for chunk in stmt_byte_chunks:
            f.write(chunk)

    # -------------------------------------------------------------
    # Step 70: Route summary
    # -------------------------------------------------------------
    nbill = {}
    ccf = {}
    billed = {}
    adj_sum = {}
    late_cnt = {}
    aged = {}  # (route, bucket) -> float

    # Parse bills
    for line in bills_lines[1:]:
        parts = line.rstrip("\r\n").split("|")
        r = parts[2]
        nbill[r] = nbill.get(r, 0) + 1
        ccf[r] = ccf.get(r, 0) + int(parts[7])
        billed[r] = billed.get(r, 0.0) + float(parts[13])
        adj_sum[r] = adj_sum.get(r, 0.0) + float(parts[10])

    # Aging: includes every balance forward on the route
    for acct_id, ag in aging.items():
        r = ag["route"]
        b = ag["bucket"]
        aged[(r, b)] = aged.get((r, b), 0.0) + ag["bal"]

    # Late notices
    for line in late_notices:
        parts = line.rstrip("\r\n").split("|")
        r = parts[2]
        late_cnt[r] = late_cnt.get(r, 0) + 1

    summary_lines = []
    summary_lines.append("route|bills|usage_ccf|billed|adjustments|late_notices|aged_current|aged_30|aged_60|aged_90\n")

    t_bills = 0
    t_ccf = 0
    t_billed = 0.0
    t_adj = 0.0
    t_late = 0
    t_aged = [0.0, 0.0, 0.0, 0.0]

    for r in sorted(nbill.keys()):
        late_str = str(late_cnt[r]) if r in late_cnt else ""
        a0 = aged.get((r, 0), 0.0)
        a1 = aged.get((r, 1), 0.0)
        a2 = aged.get((r, 2), 0.0)
        a3 = aged.get((r, 3), 0.0)

        # billed[r] and adj_sum[r] printed with %.6g in gawk
        summary_lines.append(
            f"{r}|{nbill[r]}|{ccf[r]}|{billed[r]:.6g}|{adj_sum[r]:.6g}|{late_str}|"
            f"{a0:.2f}|{a1:.2f}|{a2:.2f}|{a3:.2f}\n"
        )

        t_bills += nbill[r]
        t_ccf += ccf[r]
        t_billed += billed[r]
        t_adj += adj_sum[r]
        t_late += late_cnt.get(r, 0)
        t_aged[0] += a0
        t_aged[1] += a1
        t_aged[2] += a2
        t_aged[3] += a3

    summary_lines.append(
        f"TOTAL|{t_bills}|{t_ccf}|{t_billed:.6g}|{t_adj:.6g}|{t_late}|"
        f"{t_aged[0]:.2f}|{t_aged[1]:.2f}|{t_aged[2]:.2f}|{t_aged[3]:.2f}\n"
    )

    with open(out_dir / "route_summary.psv", "w", encoding="utf-8") as f:
        for s_line in summary_lines:
            f.write(s_line)

    # -------------------------------------------------------------
    # Step 80: Exceptions and run log
    # -------------------------------------------------------------
    all_exceptions = exc_10 + exc_20 + exc_30 + exc_40 + exc_50 + exc_60
    exc_counts = {}
    for exc in all_exceptions:
        code = exc[1]
        exc_counts[code] = exc_counts.get(code, 0) + 1

    with open(out_dir / "exceptions.psv", "w", encoding="utf-8") as f:
        f.write("step|code|acct_id|detail\n")
        for step_num, code, acct_id, detail in all_exceptions:
            f.write(f"{step_num}|{code}|{acct_id}|{detail}\n")

    # Run log totals from bills.psv
    nbill_tot = 0
    base_tot = 0.0
    usage_tot = 0.0
    adjust_tot = 0.0
    fees_tot = 0.0
    total_tot = 0.0
    ncredit_tot = 0

    for line in bills_lines[1:]:
        parts = line.rstrip("\r\n").split("|")
        nbill_tot += 1
        base_tot += float(parts[8])
        usage_tot += float(parts[9])
        adjust_tot += float(parts[10])
        fees_tot += float(parts[12])
        tot_val = float(parts[13])
        total_tot += tot_val
        if tot_val <= 0:
            ncredit_tot += 1

    log_lines = []
    log_lines.append(f"HARBOR VALLEY WATER NIGHTLY BILLING RUN {run_date} BATCH {batch} CYCLE {cycle}\n")
    log_lines.append(f"READS RECEIVED {stats.get('reads_in', 0)}\n")
    log_lines.append(f"READS ACCEPTED {stats.get('reads_ok', 0)}\n")
    log_lines.append(f"READS MATCHED {stats.get('reads_matched', 0)}\n")
    log_lines.append(f"ACCOUNTS ON FILE {stats.get('accounts_on_file', 0)}\n")
    log_lines.append(f"BILLS PRODUCED {nbill_tot}\n")
    log_lines.append(f"CREDIT BILLS {ncredit_tot}\n")
    log_lines.append(f"LATE NOTICES {stats.get('late_notices', 0)}\n")
    def ofmt_2f(x: float) -> str:
        r = round(x, 2)
        if r == int(r):
            return str(int(r))
        return f"{r:.2f}"

    log_lines.append(f"BASE CHARGES {ofmt_2f(base_tot)}\n")
    log_lines.append(f"USAGE CHARGES {ofmt_2f(usage_tot)}\n")
    log_lines.append(f"ADJUSTMENTS {ofmt_2f(adjust_tot)}\n")
    log_lines.append(f"LATE FEES {ofmt_2f(fees_tot)}\n")
    log_lines.append(f"TOTAL BILLED {ofmt_2f(total_tot)}\n")
    avg_bill = total_tot / nbill_tot if nbill_tot > 0 else 0.0
    log_lines.append(f"AVERAGE BILL {avg_bill:.6g}\n")
    log_lines.append(f"EXCEPTIONS {len(all_exceptions)}\n")

    for c in sorted(exc_counts.keys()):
        log_lines.append(f"  {c} {exc_counts[c]}\n")

    with open(out_dir / "run_log.txt", "w", encoding="utf-8") as f:
        for l_line in log_lines:
            f.write(l_line)

def main():
    if len(sys.argv) != 3:
        print(f"usage: {sys.argv[0]} <in_dir> <out_dir>", file=sys.stderr)
        sys.exit(2)
    in_dir = Path(sys.argv[1])
    out_dir = Path(sys.argv[2])
    run(in_dir, out_dir)

if __name__ == "__main__":
    main()
