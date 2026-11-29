#!/usr/bin/env python3
import sys
import os
import time
import re

# Harbor Valley Water nightly billing batch cutover
# Emulates the 8 GNU Awk scripts under /app/legacy running with LC_ALL=C TZ=America/Los_Angeles

os.environ['LC_ALL'] = 'C'
os.environ['TZ'] = 'America/Los_Angeles'
time.tzset()


def day_start(d: str) -> int:
    parts = d.split('-')
    t = (int(parts[0]), int(parts[1]), int(parts[2]), 0, 0, 0, 0, 0, -1)
    return int(time.mktime(t))


def add_days(d: str, n: int) -> str:
    st = day_start(d) + n * 86400
    lt = time.localtime(st)
    return time.strftime("%Y-%m-%d", lt)


def awk_toupper_c(s: str) -> str:
    # In LC_ALL=C, ASCII bytes 'a'-'z' are converted to 'A'-'Z'.
    # High UTF-8 bytes remain unchanged.
    b = s.encode('utf-8')
    res = bytearray()
    for byte in b:
        if 97 <= byte <= 122:
            res.append(byte - 32)
        else:
            res.append(byte)
    return res.decode('utf-8')


def awk_g_fmt(val: float) -> str:
    # Default AWK print formatting uses OFMT = "%.6g"
    # If the value is an integer (e.g. 10.0), AWK prints it as integer ("10").
    if val == int(val):
        return str(int(val))
    return "%.6g" % val


def awk_2f_fmt(val: float) -> str:
    # In step 80, OFMT = "%.2f".
    # If the value is an integer (e.g. 10.0 or 0.0), it prints as integer ("10" or "0").
    # Otherwise, it formats with "%.2f".
    if val == int(val):
        return str(int(val))
    return "%.2f" % val


def awk_match_cat(memo: str) -> str:
    # In AWK, match(memo, /LEAK|LEAKAGE ADJ|WAIVE|METER SWAP|ADJ/) uses POSIX leftmost-longest.
    # If multiple keywords start at the earliest position, the longest one is chosen.
    keywords = ["LEAK", "LEAKAGE ADJ", "WAIVE", "METER SWAP", "ADJ"]
    best_pos = len(memo) + 1
    best_len = -1
    best_kw = "ADJ"
    for kw in keywords:
        pos = memo.find(kw)
        if pos != -1:
            if pos < best_pos or (pos == best_pos and len(kw) > best_len):
                best_pos = pos
                best_len = len(kw)
                best_kw = kw
    return best_kw


def run(in_dir: str, out_dir: str):
    os.makedirs(out_dir, exist_ok=True)

    # Read run.txt
    run_date = ""
    batch = ""
    cycle = ""
    with open(os.path.join(in_dir, "run.txt"), "r", encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line:
                continue
            k, v = line.split("=", 1)
            if k == "run_date":
                run_date = v
            elif k == "batch":
                batch = v
            elif k == "cycle":
                cycle = v

    exceptions = []  # list of (step_str, code, acct_id, detail)
    stats = {}

    def exc(step: str, code: str, acct_id: str, detail: str):
        exceptions.append((step, code, acct_id, detail))

    # ==========================================
    # Step 10: validate reads, compute consumption
    # ==========================================
    nin = 0
    nok = 0
    first_read = {}
    reads_ok = []  # tuples: (id, read_date, prev_date, days, usage, read_type, reading, prev_reading)

    with open(os.path.join(in_dir, "reads.psv"), "r", encoding="utf-8") as f:
        header = f.readline()
        for line in f:
            line = line.rstrip("\n")
            if not line:
                continue
            nin += 1
            fields = line.split("|")
            acct_id = fields[0]
            read_date = fields[1]
            prev_date = fields[2]
            reading = fields[3]
            prev_reading = fields[4]
            read_type = fields[5]

            if acct_id in first_read:
                exc("10", "DUP_READ", acct_id, f"read of {read_date} ignored, already have {first_read[acct_id]}")
                continue
            first_read[acct_id] = read_date

            if read_type not in ("A", "E", "R"):
                exc("10", "BAD_TYPE", acct_id, f"read type '{read_type}'")
                continue

            days = int((day_start(read_date) - day_start(prev_date)) / 86400)
            if days < 1 or days > 62:
                exc("10", "BAD_PERIOD", acct_id, f"{prev_date} to {read_date}")
                continue

            cur_num = int(reading)
            prev_num = int(prev_reading)
            if cur_num < prev_num:
                usage = cur_num + (10 ** len(prev_reading)) - prev_num
                exc("10", "ROLLOVER", acct_id, f"{len(prev_reading)}-digit register {prev_reading} -> {reading}")
            else:
                usage = cur_num - prev_num

            if usage == 0:
                exc("10", "ZERO_USE", acct_id, f"no consumption {prev_date} to {read_date}")

            nok += 1
            reads_ok.append((acct_id, read_date, prev_date, days, usage, read_type, reading, prev_reading))

    stats["reads_in"] = nin
    stats["reads_ok"] = nok

    # ==========================================
    # Step 20: attach account master data
    # ==========================================
    # Master accounts list from accounts.psv (used by step 20 and step 50)
    master_accounts = []
    acct_name = {}
    acct_class = {}
    acct_route = {}
    acct_addr = {}
    acct_msize = {}
    acct_autopay = {}
    acct_bal_fwd = {}
    acct_bal_date = {}

    with open(os.path.join(in_dir, "accounts.psv"), "r", encoding="utf-8") as f:
        header = f.readline()
        for line in f:
            line = line.rstrip("\n")
            if not line:
                continue
            f_acc = line.split("|")
            aid = f_acc[0]
            master_accounts.append(aid)
            acct_name[aid] = f_acc[1]
            acct_class[aid] = f_acc[2]
            acct_route[aid] = f_acc[3]
            acct_addr[aid] = f_acc[4]
            acct_msize[aid] = f_acc[5]
            acct_autopay[aid] = f_acc[6]
            acct_bal_fwd[aid] = f_acc[7]
            acct_bal_date[aid] = f_acc[8]

    # In 20_accounts.awk:
    # id = $1
    # if (name[id] == "") { exc("UNKNOWN_ACCT", ...); next }
    # Accessing name[id] creates name[id] = "" in AWK's associative array!
    awk_step20_names = dict(acct_name)
    awk_step20_routes = dict(acct_route)

    nmatch = 0
    have_read = set()
    joined = []

    for r in reads_ok:
        aid = r[0]
        if aid not in awk_step20_names or awk_step20_names[aid] == "":
            awk_step20_names[aid] = ""
            if aid not in awk_step20_routes:
                awk_step20_routes[aid] = ""
            exc("20", "UNKNOWN_ACCT", aid, f"read of {r[1]} for an account not in the master extract")
            continue
        have_read.add(aid)

        if r[5] == "E" and acct_class[aid] == "I":
            exc("20", "EST_INDUSTRIAL", aid, "estimated read on an industrial meter")

        joined.append((
            aid, acct_name[aid], acct_class[aid], acct_route[aid], acct_addr[aid],
            acct_msize[aid], acct_autopay[aid], r[1], r[2], r[3], r[4], r[5], r[6], r[7]
        ))
        nmatch += 1

    # In awk:
    # PROCINFO["sorted_in"] = "@ind_str_asc"
    # for (id in name) if (!(id in have_read)) exc("NO_READ", ...)
    for aid in sorted(awk_step20_names.keys()):
        if aid not in have_read:
            nm_val = awk_step20_names[aid]
            rt_val = awk_step20_routes[aid]
            exc("20", "NO_READ", aid, f"cycle {cycle} route {rt_val} no read for {nm_val}")

    stats["accounts_on_file"] = len(awk_step20_names)
    stats["reads_matched"] = nmatch

    # ==========================================
    # Step 30: price consumption
    # ==========================================
    base_service = {}
    tier_upto = {}
    tier_price = {}
    tier_nblock = {}
    review_level = {}

    with open(os.path.join(in_dir, "rates.psv"), "r", encoding="utf-8") as f:
        header = f.readline()
        for line in f:
            line = line.rstrip("\n")
            if not line:
                continue
            rf = line.split("|")
            kind = rf[0]
            code = rf[1]
            if kind == "BASE":
                base_service[code] = float(rf[4])
            elif kind == "TIER":
                t_num = int(rf[2])
                tier_upto[(code, t_num)] = float(rf[3])
                tier_price[(code, t_num)] = float(rf[4])
                if code not in tier_nblock or t_num > tier_nblock[code]:
                    tier_nblock[code] = t_num
            elif kind == "REVIEW":
                review_level[code] = rf[4]

    rated = []  # list of tuples: (joined_tuple, base_str, charge_str, current_str)
    usage_chg_map = {}  # aid -> charge_str

    for j in joined:
        aid = j[0]
        cls = j[2]
        msize = j[5]
        days = j[9]
        usage = j[10]

        base = base_service[msize] * days / 30.0

        charge = 0.0
        billed = 0.0
        max_b = tier_nblock.get(cls, 0)
        for b in range(1, max_b + 1):
            if usage <= billed:
                break
            top = tier_upto[(cls, b)] * days / 30.0
            q = (usage if usage < top else top) - billed
            charge += q * tier_price[(cls, b)]
            billed += q

        avg = usage / days
        r_str = review_level.get(cls, "")
        is_high = False
        if r_str == "":
            is_high = True
        else:
            if avg > float(r_str):
                is_high = True

        if is_high:
            exc("30", "HIGH_USE", aid, f"AVG {awk_g_fmt(avg)} CCF/DAY, REVIEW LEVEL {r_str}")

        current = base + charge
        s_base = "%.2f" % base
        s_charge = "%.2f" % charge
        s_curr = "%.2f" % current

        usage_chg_map[aid] = s_charge
        rated.append((j, s_base, s_charge, s_curr))

    # ==========================================
    # Step 40: post adjustment memos
    # ==========================================
    gl = {
        "LEAK": "4410",
        "LEAKAGE ADJ": "4415",
        "WAIVE": "4420",
        "METER SWAP": "4430",
        "ADJ": "4400"
    }
    review_limit = 500

    adj_lines = {}  # aid -> list of (seq, gl_code, cat, s_amt, memo)
    adj_total_str = {}  # aid -> float accumulated from the s_amt printed lines

    with open(os.path.join(in_dir, "adjustments.psv"), "r", encoding="utf-8") as f:
        header = f.readline()
        for line in f:
            line = line.rstrip("\n")
            if not line:
                continue
            af = line.split("|")
            aid = af[0]
            amt_raw = af[1]
            memo = af[2]
            entered_by = af[3]

            if aid not in usage_chg_map:
                exc("40", "ADJ_NO_BILL", aid, f"not billed tonight, memo {amt_raw} {memo}")
                continue

            if amt_raw.endswith("CR"):
                amt = -float(amt_raw[:-2])
            else:
                amt = float(amt_raw)

            if not amt_raw.endswith("CR") and float(amt_raw) == 0:
                continue

            lead_val = float(amt_raw[:-2] if amt_raw.endswith("CR") else amt_raw)
            if lead_val > review_limit:
                exc("40", "LARGE_ADJ", aid, f"{amt_raw} {memo} by {entered_by}")

            cat = awk_match_cat(memo)

            if cat == "LEAKAGE ADJ":
                m_pct = re.search(r"[0-9]+ PCT", memo)
                if m_pct:
                    pct_str = m_pct.group(0)[:-4]
                    if float(pct_str) > 50:
                        exc("40", "LEAKAGE_APPROVAL", aid, f"{pct_str} PCT {amt_raw} {memo} by {entered_by}")

            u_chg = float(usage_chg_map[aid])
            if cat == "LEAK" and -amt > u_chg / 2.0:
                amt_disp = awk_g_fmt(-amt)
                exc("40", "LEAK_CAP", aid, f"credit {amt_disp} reduced to half the usage charge {usage_chg_map[aid]}")
                amt = -(u_chg / 2.0)

            if aid not in adj_lines:
                adj_lines[aid] = []

            seq = len(adj_lines[aid]) + 1
            s_amt = "%.2f" % amt
            adj_lines[aid].append((seq, gl[cat], cat, s_amt, memo))

    for aid, items in adj_lines.items():
        tot = 0.0
        for it in items:
            tot += float(it[3])
        adj_total_str[aid] = tot

    # ==========================================
    # Step 50: balance-forward aging and late notices
    # ==========================================
    hold = {}
    hold_until = {}
    with open(os.path.join(in_dir, "holds.psv"), "r", encoding="utf-8") as f:
        header = f.readline()
        for line in f:
            line = line.rstrip("\n")
            if not line:
                continue
            hf = line.split("|")
            hold[hf[0]] = hf[1]
            hold_until[hf[0]] = hf[2]

    GRACE = 10
    MIN_BAL = 5
    FEE_PCT = 0.015
    MIN_FEE = 5

    run_t = day_start(run_date)
    shutoff = add_days(run_date, 15)

    aging_out = {}  # aid -> (route, bucket, s_bal, s_fee, due)
    late_notices = []
    nlate = 0

    # In 50_due.awk, accounts.psv is processed in original file order
    for aid in master_accounts:
        bal_str = acct_bal_fwd[aid]
        bal = float(bal_str)
        if bal == 0:
            continue

        name = acct_name[aid]
        route = acct_route[aid]
        bal_date = acct_bal_date[aid]
        due = add_days(bal_date, 21)
        past = int((run_t - day_start(due)) / 86400)
        bucket = int(past / 30)
        if bucket > 3:
            bucket = 3

        if past < 0 and past >= -14 and bal >= 1000:
            exc("50", "DUE_SOON", aid, f"balance {bal_str} due {due} in {-past} days, late fee would be {awk_g_fmt(bal * FEE_PCT)}")

        fee = 0.0
        if past > GRACE and bal >= MIN_BAL:
            if aid in hold and (hold_until[aid] == "" or hold_until[aid] >= run_date):
                exc("50", "LATE_HELD", aid, f"{hold[aid]} hold, {past} days past due")
            else:
                fee = bal * FEE_PCT
                if fee < MIN_FEE:
                    fee = float(MIN_FEE)
                s_fee_ln = "%.2f" % fee
                late_notices.append((aid, name, route, f"{bal:.2f}", due, past, s_fee_ln, shutoff))
                nlate += 1

        s_bal = "%.2f" % bal
        s_fee = "%.2f" % fee
        aging_out[aid] = (route, bucket, s_bal, s_fee, due)

    stats["late_notices"] = nlate

    with open(os.path.join(out_dir, "late_notices.psv"), "w", encoding="utf-8") as f:
        f.write("acct_id|name|route|bal_fwd|due_date|days_past|late_fee|shutoff_date\n")
        for ln in late_notices:
            f.write(f"{ln[0]}|{ln[1]}|{ln[2]}|{ln[3]}|{ln[4]}|{ln[5]}|{ln[6]}|{ln[7]}\n")

    # ==========================================
    # Step 60: bills and printed statements
    # ==========================================
    terms = {"R": 21, "C": 30, "I": 15}
    RULE = "=" * 80
    STUB_TMPL = "RETURN WITH PAYMENT  ACCT @ACCT@  @NAME@  DUE @DUE@  PAY @AMT@"

    bills_dict = {}
    for r in rated:
        j = r[0]
        aid = j[0]
        route = j[3]
        key = f"{route}\034{aid}"
        bills_dict[key] = r

    bills_lines = []
    stmt_lines = []

    stmt_lines.append(RULE + "\n")

    def pad_slice(s_bytes: bytes, width: int) -> bytes:
        sliced = s_bytes[:width]
        if len(sliced) < width:
            sliced += b" " * (width - len(sliced))
        return sliced

    def money_line(label: str, s_amt: str) -> str:
        return f"  {label:<56}{float(s_amt):12.2f}\n"

    for k in sorted(bills_dict.keys()):
        r = bills_dict[k]
        j, s_base, s_charge, s_curr = r
        aid = j[0]
        nm = j[1]
        cls = j[2]
        route = j[3]
        addr = j[4]
        msize = j[5]
        autopay = j[6]
        read_date = j[7]
        prev_date = j[8]
        days = j[9]
        usage = j[10]
        read_type = j[11]
        cur_reg = j[12]
        prev_reg = j[13]

        owing = aid in aging_out
        bal_str = aging_out[aid][2] if owing else "0.00"
        fee_str = aging_out[aid][3] if owing else "0.00"
        bal_due_str = aging_out[aid][4] if owing else ""

        bal_float = float(bal_str) if owing else 0.0
        fee_float = float(fee_str) if owing else 0.0
        a_tot = adj_total_str.get(aid, 0.0)

        total = float(s_curr) + a_tot + bal_float + fee_float
        s_total = "%.2f" % total
        due = add_days(run_date, terms[cls])

        s_adj_total = "%.2f" % a_tot
        b_line = (
            f"{aid}|{awk_toupper_c(nm)}|{route}|{cls}|{read_type}|{read_date}|"
            f"{days}|{usage}|{s_base}|{s_charge}|{s_adj_total}|"
            f"{bal_str}|{fee_str}|{s_total}|{due}|{addr}\n"
        )
        bills_lines.append({
            "aid": aid,
            "b_line": b_line,
            "route": route,
            "usage": usage,
            "s_base": s_base,
            "s_charge": s_charge,
            "s_adj": s_adj_total,
            "s_fee": fee_str,
            "s_total": s_total
        })

        nm_bytes = nm.encode("utf-8")
        if len(nm_bytes) > 24:
            exc("60", "NAME_TRUNC", aid, nm)

        stmt_lines.append(f"{'HARBOR VALLEY WATER':<40}{('STATEMENT DATE ' + run_date):>40}\n")

        line2_part1 = f"ACCOUNT {aid:<9} ".encode("utf-8")
        line2_name = pad_slice(nm_bytes, 24)
        line2_part2 = f"  ROUTE {route:<6} CLASS {cls}\n".encode("utf-8")
        stmt_lines.append((line2_part1 + line2_name + line2_part2).decode("utf-8", errors="surrogateescape"))

        addr_bytes = addr.encode("utf-8")
        line3_part1 = b"SERVICE " + pad_slice(addr_bytes, 40)
        line3_part2 = f"  METER {msize} IN\n".encode("utf-8")
        stmt_lines.append((line3_part1 + line3_part2).decode("utf-8", errors="surrogateescape"))

        est_str = " ESTIMATED" if read_type == "E" else ""
        stmt_lines.append(f"PERIOD  {prev_date} TO {read_date} {days:3d} DAYS  READ {cur_reg} PREV {prev_reg}{est_str}\n")
        if read_type == "R":
            stmt_lines.append("        ** REBILL - REPLACES THE BILL ISSUED FOR THIS PERIOD **\n")
        stmt_lines.append(f"USAGE   {usage} CCF\n")

        stmt_lines.append(money_line(f"BASE CHARGE {msize} IN METER", s_base))
        stmt_lines.append(money_line("WATER USAGE", s_charge))

        if aid in adj_lines:
            for item in adj_lines[aid]:
                _, a_gl, _, item_s_amt, a_memo = item
                memo_b = pad_slice(a_memo.encode("utf-8"), 44)
                rest = f" GL {a_gl:<8}{float(item_s_amt):12.2f}\n".encode("utf-8")
                stmt_lines.append((b"  " + memo_b + rest).decode("utf-8", errors="surrogateescape"))

        if owing:
            stmt_lines.append(money_line(f"BALANCE FORWARD, DUE {bal_due_str}", bal_str))
            if fee_float > 0:
                stmt_lines.append(money_line("LATE FEE", fee_str))

        stmt_lines.append(money_line("TOTAL AMOUNT DUE", s_total))

        if total <= 0:
            stmt_lines.append("  CREDIT BALANCE - NO PAYMENT DUE\n")
        elif autopay == "Y":
            stmt_lines.append(f"  AUTOPAY: {s_total} WILL BE DRAFTED ON {due}\n")
        else:
            stub = STUB_TMPL
            if len(aid) <= 4:
                acct_sub = "XXXX" + aid
            else:
                acct_sub = "XXXX" + aid[-4:]
            stub = stub.replace("@ACCT@", acct_sub)
            nm_upper = awk_toupper_c(nm)
            stub = stub.replace("@NAME@", nm_upper.replace("&", "@NAME@"))
            stub = stub.replace("@DUE@", due)
            stub = stub.replace("@AMT@", s_total)
            stmt_lines.append(stub + "\n")

        stmt_lines.append(RULE + "\n")

    with open(os.path.join(out_dir, "bills.psv"), "w", encoding="utf-8") as f:
        f.write("acct_id|name|route|class|read_type|read_date|days|usage|base|usage_chg|adjustments|bal_fwd|late_fee|total_due|due_date|service_addr\n")
        for b in bills_lines:
            f.write(b["b_line"])

    with open(os.path.join(out_dir, "statements.txt"), "w", encoding="utf-8", errors="surrogateescape") as f:
        f.writelines(stmt_lines)

    # ==========================================
    # Step 70: route summary
    # ==========================================
    route_nbill = {}
    route_ccf = {}
    route_billed = {}
    route_adj = {}

    for b in bills_lines:
        r = b["route"]
        u = b["usage"]
        tot = float(b["s_total"])
        adj = float(b["s_adj"])
        route_nbill[r] = route_nbill.get(r, 0) + 1
        route_ccf[r] = route_ccf.get(r, 0) + u
        route_billed[r] = route_billed.get(r, 0.0) + tot
        route_adj[r] = route_adj.get(r, 0.0) + adj

    aged = {}
    for aid, ag_data in aging_out.items():
        r = ag_data[0]
        bucket = ag_data[1]
        bal = float(ag_data[2])
        aged[(r, bucket)] = aged.get((r, bucket), 0.0) + bal

    route_late = {}
    for ln in late_notices:
        r = ln[2]
        route_late[r] = route_late.get(r, 0) + 1

    summary_lines = []
    summary_lines.append("route|bills|usage_ccf|billed|adjustments|late_notices|aged_current|aged_30|aged_60|aged_90\n")

    t_bills = 0
    t_ccf = 0
    t_billed = 0.0
    t_adj = 0.0
    t_late = 0
    t_aged = [0.0, 0.0, 0.0, 0.0]

    for r in sorted(route_nbill.keys()):
        nb = route_nbill[r]
        cc = route_ccf[r]
        bi = route_billed[r]
        ad = route_adj[r]
        la_str = str(route_late[r]) if r in route_late else ""

        ag0 = aged.get((r, 0), 0.0)
        ag1 = aged.get((r, 1), 0.0)
        ag2 = aged.get((r, 2), 0.0)
        ag3 = aged.get((r, 3), 0.0)

        summary_lines.append(
            f"{r}|{nb}|{cc}|{awk_g_fmt(bi)}|{awk_g_fmt(ad)}|{la_str}|"
            f"{ag0:.2f}|{ag1:.2f}|{ag2:.2f}|{ag3:.2f}\n"
        )

        t_bills += nb
        t_ccf += cc
        t_billed += bi
        t_adj += ad
        t_late += route_late.get(r, 0)
        t_aged[0] += ag0
        t_aged[1] += ag1
        t_aged[2] += ag2
        t_aged[3] += ag3

    summary_lines.append(
        f"TOTAL|{t_bills}|{t_ccf}|{awk_g_fmt(t_billed)}|{awk_g_fmt(t_adj)}|{t_late}|"
        f"{t_aged[0]:.2f}|{t_aged[1]:.2f}|{t_aged[2]:.2f}|{t_aged[3]:.2f}\n"
    )

    with open(os.path.join(out_dir, "route_summary.psv"), "w", encoding="utf-8") as f:
        f.writelines(summary_lines)

    # ==========================================
    # Step 80: exceptions file and control totals
    # ==========================================
    with open(os.path.join(out_dir, "exceptions.psv"), "w", encoding="utf-8") as f:
        f.write("step|code|acct_id|detail\n")
        for e in exceptions:
            f.write(f"{e[0]}|{e[1]}|{e[2]}|{e[3]}\n")

    exc_counts = {}
    for e in exceptions:
        code = e[1]
        exc_counts[code] = exc_counts.get(code, 0) + 1

    tot_base = 0.0
    tot_usage = 0.0
    tot_adjust = 0.0
    tot_fees = 0.0
    tot_total = 0.0
    ncredit = 0

    for b in bills_lines:
        tot_base += float(b["s_base"])
        tot_usage += float(b["s_charge"])
        tot_adjust += float(b["s_adj"])
        tot_fees += float(b["s_fee"])
        t_val = float(b["s_total"])
        tot_total += t_val
        if t_val <= 0:
            ncredit += 1

    nbills_count = len(bills_lines)
    avg_bill = (tot_total / nbills_count) if nbills_count > 0 else 0.0

    run_log_lines = []
    run_log_lines.append(f"HARBOR VALLEY WATER NIGHTLY BILLING RUN {run_date} BATCH {batch} CYCLE {cycle}\n")
    run_log_lines.append(f"READS RECEIVED {stats['reads_in']}\n")
    run_log_lines.append(f"READS ACCEPTED {stats['reads_ok']}\n")
    run_log_lines.append(f"READS MATCHED {stats['reads_matched']}\n")
    run_log_lines.append(f"ACCOUNTS ON FILE {stats['accounts_on_file']}\n")
    run_log_lines.append(f"BILLS PRODUCED {nbills_count}\n")
    run_log_lines.append(f"CREDIT BILLS {ncredit}\n")
    run_log_lines.append(f"LATE NOTICES {stats['late_notices']}\n")
    run_log_lines.append(f"BASE CHARGES {awk_2f_fmt(tot_base)}\n")
    run_log_lines.append(f"USAGE CHARGES {awk_2f_fmt(tot_usage)}\n")
    run_log_lines.append(f"ADJUSTMENTS {awk_2f_fmt(tot_adjust)}\n")
    run_log_lines.append(f"LATE FEES {awk_2f_fmt(tot_fees)}\n")
    run_log_lines.append(f"TOTAL BILLED {awk_2f_fmt(tot_total)}\n")
    run_log_lines.append(f"AVERAGE BILL {awk_g_fmt(avg_bill)}\n")
    run_log_lines.append(f"EXCEPTIONS {len(exceptions)}\n")

    for code in sorted(exc_counts.keys()):
        run_log_lines.append(f"  {code} {exc_counts[code]}\n")

    with open(os.path.join(out_dir, "run_log.txt"), "w", encoding="utf-8") as f:
        f.writelines(run_log_lines)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print(f"usage: {sys.argv[0]} <in_dir> <out_dir>", file=sys.stderr)
        sys.exit(2)
    run(sys.argv[1], sys.argv[2])
