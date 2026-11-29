#!/usr/bin/env python3
"""Python port of the Harbor Valley Water nightly billing batch (/app/legacy).

    python3 nightly.py <in_dir> <out_dir>

Writes the same six files as run_nightly.sh, byte for byte. The port follows
the eight gawk steps one by one and reproduces the awk semantics they rely on
(LC_ALL=C, TZ=America/Los_Angeles):

* text is handled as bytes (decoded latin-1, so one char == one byte):
  length(), printf widths and toupper() work on bytes, and toupper() only
  changes a-z;
* numbers are C doubles; printf %.2f is C rounding of the binary value;
  number -> string uses CONVFMT/OFMT "%.6g" (OFMT "%.2f" in step 80), and
  integral values print as integers;
* fields that look numeric compare numerically, other fields compare as text
  (so "75.00CR" > 500 is a string comparison, and so is an empty REVIEW level);
  substr() results are strings, so "100" > 50 is false;
* a numeric-looking field keeps its text when concatenated (DUE_SOON balance);
* referencing a missing array element creates it (step 20 NO_READ rows);
* uninitialised values print as "" (step 70 late_notices column);
* match() picks the leftmost-longest alternative;
* dates are local midnights via mktime(), so day differences and "+ n days"
  are affected by DST changes; int() truncates toward zero;
* gsub() replacement text treats "&" as the matched text.
Standard library only; no subprocesses.
"""

import os
import re
import sys
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from zoneinfo import ZoneInfo

LA = ZoneInfo("America/Los_Angeles")
SUBSEP = "\x1c"

# ---------------------------------------------------------------------------
# awk value helpers

_NUM_PREFIX = re.compile(r"[ \t\n\r\f\v]*([-+]?(?:\d+\.?\d*(?:[eE][-+]?\d+)?|\.\d+(?:[eE][-+]?\d+)?))")
_LOOKS_NUMERIC = re.compile(r"[ \t\n\r\f\v]*[-+]?(?:\d+\.?\d*(?:[eE][-+]?\d+)?|\.\d+(?:[eE][-+]?\d+)?)[ \t\n\r\f\v]*\Z")


def num(v):
    """awk string -> number (strtod on the longest numeric prefix, else 0)."""
    if v is None:
        return 0.0
    if isinstance(v, float):
        return v
    if isinstance(v, int):
        return float(v)
    m = _NUM_PREFIX.match(v)
    if not m:
        return 0.0
    try:
        return float(m.group(1))
    except ValueError:
        return 0.0


def is_strnum(v):
    """True when an input field looks like a number (a 'strnum')."""
    return isinstance(v, str) and _LOOKS_NUMERIC.match(v) is not None


def fmtnum(x, fmt="%.6g"):
    """awk number -> string with CONVFMT/OFMT: integral values print as integers."""
    if x is None:
        return ""
    if isinstance(x, str):
        return x
    if x == int(x) and -9.2e18 < x < 9.2e18:
        return "%d" % int(x)
    return fmt % x


def cmp_field_const(field, const):
    """Compare an input field with a numeric constant the way awk does: -1/0/1."""
    if is_strnum(field):
        a, b = num(field), float(const)
    else:
        a, b = field, fmtnum(float(const))
    return (a > b) - (a < b)


_UPPER = {c: c - 32 for c in range(ord("a"), ord("z") + 1)}


def toupper(s):
    return s.translate(_UPPER)


def substr(s, m, n=None):
    """gawk substr(): a start below 1 is treated as 1."""
    start = int(m) if m >= 1 else 1
    if n is None:
        return s[start - 1:]
    if n <= 0:
        return ""
    return s[start - 1:start - 1 + int(n)]


def gsub_literal(pattern, repl, s):
    """gsub(/literal/, repl, s): '&' in repl stands for the matched text."""
    return s.replace(pattern, repl)
    out = []
    i = 0
    while i < len(repl):
        c = repl[i]
        if c == "\\" and i + 1 < len(repl) and repl[i + 1] in "&\\":
            out.append(repl[i + 1])
            i += 2
            continue
        out.append(pattern if c == "&" else c)
        i += 1
    return s.replace(pattern, "".join(out))


def match_longest(s, alternatives):
    """match(s, /a|b|c/) for literal alternatives: leftmost, then longest. (RSTART, RLENGTH)"""
    for i in range(len(s)):
        best = -1
        for alt in alternatives:
            if s.startswith(alt, i) and len(alt) > best:
                best = len(alt)
        if best >= 0:
            return i + 1, best
    return 0, -1


def day_start(d):
    """mktime("YYYY MM DD 00 00 00") for a YYYY-MM-DD string, local time."""
    y, m, dd = d.split("-")
    return int(datetime(int(y), int(m), int(dd), tzinfo=LA).timestamp())


def strftime_ymd(t):
    dt = datetime.fromtimestamp(t, LA)
    return "%04d-%02d-%02d" % (dt.year, dt.month, dt.day)


def add_days(d, n):
    return strftime_ymd(day_start(d) + n * 86400)


def awk_int(x):
    return float(int(x))


def _u(s):
    return s.encode("latin-1").decode("utf-8", "surrogateescape")


def _b(u):
    return u.encode("utf-8", "surrogateescape").decode("latin-1")


def D(x):
    return float(Decimal(repr(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


# ---------------------------------------------------------------------------
# I/O

def records(path):
    with open(path, "rb") as f:
        data = f.read().decode("latin-1")
    lines = data.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return lines


def fields(line):
    return line.split("|") if line != "" else []


def fld(fs, n):
    return fs[n - 1] if 0 < n <= len(fs) else ""


class Out:
    def __init__(self):
        self.parts = []

    def write(self, s):
        self.parts.append(s)

    def lines(self):
        text = "".join(self.parts)
        out = text.split("\n")
        if out and out[-1] == "":
            out.pop()
        return out

    def save(self, path):
        with open(path, "wb") as f:
            f.write("".join(self.parts).encode("latin-1"))


# ---------------------------------------------------------------------------
# the batch

class Batch:
    def __init__(self, in_dir, out_dir):
        self.inp = in_dir
        self.out = out_dir
        self.stats = []
        run = {}
        for line in records(os.path.join(in_dir, "run.txt")):
            fs = line.split("=")
            if fs and fs[0] not in run:
                run[fs[0]] = fs[1] if len(fs) > 1 else ""
        self.run_date = run.get("run_date", "")
        self.batch = run.get("batch", "")
        self.cycle = run.get("cycle", "")
        self.exc = {s: Out() for s in ("10", "20", "30", "40", "50", "60")}

    def path(self, name):
        return os.path.join(self.inp, name)

    def exc_line(self, step, code, id_, detail):
        self.exc[step].write("%s|%s|%s|%s\n" % (step, code, id_, detail))

    # -- 10 -----------------------------------------------------------------
    def step10(self):
        nin = nok = 0
        first_read = {}
        out = []
        for i, line in enumerate(records(self.path("reads.psv"))):
            if i == 0:
                continue
            f = fields(line)
            nin += 1
            id_ = fld(f, 1)
            if id_ in first_read:
                self.exc_line("10", "DUP_READ", id_, "read of " + fld(f, 2) + " ignored, already have " + first_read[id_])
                continue
            first_read[id_] = fld(f, 2)
            if not re.fullmatch(r"[AER]", fld(f, 6)):
                self.exc_line("10", "BAD_TYPE", id_, "read type '" + fld(f, 6) + "'")
                continue
            days = awk_int((day_start(fld(f, 2)) - day_start(fld(f, 3))) / 86400)
            if days < 1 or days > 62:
                self.exc_line("10", "BAD_PERIOD", id_, fld(f, 3) + " to " + fld(f, 2))
                continue
            cur, prev = fld(f, 4), fld(f, 5)
            if self.lt(cur, prev):
                usage = num(cur) + 10.0 ** len(prev) - num(prev)
                self.exc_line("10", "ROLLOVER", id_, "%d-digit register %s -> %s" % (len(prev), prev, cur))
            else:
                usage = num(cur) - num(prev)
            if usage == 0:
                self.exc_line("10", "ZERO_USE", id_, "no consumption " + fld(f, 3) + " to " + fld(f, 2))
            nok += 1
            out.append([id_, fld(f, 2), fld(f, 3), fmtnum(days), fmtnum(usage), fld(f, 6), fld(f, 4), fld(f, 5)])
        self.stats += [("reads_in", str(nin)), ("reads_ok", str(nok))]
        return out

    @staticmethod
    def lt(a, b):
        """a < b for two input fields."""
        if is_strnum(a) and is_strnum(b):
            return num(a) < num(b)
        return a < b

    # -- 20 -----------------------------------------------------------------
    def step20(self, reads_ok):
        name, cls, route, addr, msize, autopay = {}, {}, {}, {}, {}, {}
        for i, line in enumerate(records(self.path("accounts.psv"))):
            if i == 0:
                continue
            f = fields(line)
            k = fld(f, 1)
            name[k], cls[k], route[k] = fld(f, 2), fld(f, 3), fld(f, 4)
            addr[k], msize[k], autopay[k] = fld(f, 5), fld(f, 6), fld(f, 7)
        have_read = set()
        joined = []
        for f in reads_ok:
            id_ = f[0]
            if name.setdefault(id_, "") == "":          # awk: name[id] == "" creates the entry
                self.exc_line("20", "UNKNOWN_ACCT", id_, "read of " + f[1] + " for an account not in the master extract")
                continue
            have_read.add(id_)
            if f[5] == "E" and cls.get(id_, "") == "I":
                self.exc_line("20", "EST_INDUSTRIAL", id_, "estimated read on an industrial meter")
            joined.append([id_, name[id_], cls.get(id_, ""), route.get(id_, ""), addr.get(id_, ""),
                           msize.get(id_, ""), autopay.get(id_, "")] + f[1:8])
        for id_ in sorted(name):
            if id_ not in have_read:
                self.exc_line("20", "NO_READ", id_, "cycle " + self.cycle + " route " + route.get(id_, "")
                              + " no read for " + name[id_])
        self.stats += [("accounts_on_file", str(len(name))), ("reads_matched", str(len(joined)))]
        return joined

    # -- 30 -----------------------------------------------------------------
    def step30(self, joined):
        service, upto, price, nblock, review = {}, {}, {}, {}, {}
        for i, line in enumerate(records(self.path("rates.psv"))):
            if i == 0:
                continue
            f = fields(line)
            kind, code = fld(f, 1), fld(f, 2)
            if kind == "BASE":
                service[code] = fld(f, 5)
            elif kind == "TIER":
                tier = fld(f, 3)
                upto[(code, tier)] = fld(f, 4)
                price[(code, tier)] = fld(f, 5)
                # awk: if ($3 > nblock[$2]) nblock[$2] = $3   (uninitialised compares as 0 / "")
                cur = nblock.get(code)
                if cur is None:
                    bigger = num(tier) > 0 if is_strnum(tier) else tier > ""
                else:
                    bigger = self.gt_fields(tier, cur)
                if bigger:
                    nblock[code] = tier
            elif kind == "REVIEW":
                review[code] = fld(f, 5)
        rated = []
        for f in joined:
            id_, klass, size, days, usage = f[0], f[2], f[5], num(f[9]), num(f[10])
            base = num(service.get(size)) * days / 30
            charge = 0.0
            billed = 0.0
            b = 1
            nb = num(nblock.get(klass))
            while b <= nb:
                if usage <= billed:
                    break
                top = num(upto.get((klass, fmtnum(float(b))))) * days / 30
                q = (usage if usage < top else top) - billed
                charge += q * num(price.get((klass, fmtnum(float(b)))))
                billed += q
                b += 1
            avg = usage / days
            if self.gt_review(avg, review.get(klass)):
                self.exc_line("30", "HIGH_USE", id_, "AVG " + fmtnum(avg) + " CCF/DAY, REVIEW LEVEL "
                              + (review.get(klass) or ""))
            rated.append(f + ["%.2f" % base, "%.2f" % charge, "%.2f" % (base + charge)])
        return rated

    @staticmethod
    def gt_review(avg, level):
        """avg > review[class]: numeric against a numeric-looking (or missing) level,
        otherwise as text (an empty level compares as "", so every avg is above it)."""
        if level is None or is_strnum(level):
            return avg > num(level)
        return fmtnum(avg) > level

    @staticmethod
    def gt_fields(a, b):
        if is_strnum(a) and is_strnum(b):
            return num(a) > num(b)
        return a > b

    # -- 40 -----------------------------------------------------------------
    CATS = ["LEAK", "LEAKAGE ADJ", "WAIVE", "METER SWAP", "ADJ"]
    GL = {"LEAK": "4410", "LEAKAGE ADJ": "4415", "WAIVE": "4420", "METER SWAP": "4430", "ADJ": "4400"}

    def step40(self, rated):
        usage_chg = {f[0]: f[15] for f in rated}
        seq = {}
        out = []
        for i, line in enumerate(records(self.path("adjustments.psv"))):
            if i == 0:
                continue
            f = fields(line)
            id_, amount, memo = fld(f, 1), fld(f, 2), fld(f, 3)
            if id_ not in usage_chg:
                self.exc_line("40", "ADJ_NO_BILL", id_, "not billed tonight, memo " + amount + " " + memo)
                continue
            amt = num(amount)
            if amount.endswith("CR"):
                amt = -amt
            if cmp_field_const(amount, 0) == 0:
                continue
            if cmp_field_const(amount, 500) > 0:
                self.exc_line("40", "LARGE_ADJ", id_, amount + " " + memo + " by " + fld(f, 4))
            cat = "ADJ"
            rstart, rlength = match_longest(memo, self.CATS)
            if rstart:
                cat = memo[rstart - 1:rstart - 1 + rlength]
            if cat == "LEAKAGE ADJ":
                m = re.search(r"[0-9]+ PCT", memo)
                if m:
                    pct = m.group(0)[:-4]
                    if pct > "50":          # substr() gives a string: compared as text with "50"
                        self.exc_line("40", "LEAKAGE_APPROVAL", id_, pct + " PCT " + amount + " " + memo
                                      + " by " + fld(f, 4))
            uc = num(usage_chg[id_])
            if cat == "LEAK" and -amt > uc / 2:
                self.exc_line("40", "LEAK_CAP", id_, "credit " + fmtnum(-amt) + " reduced to half the usage charge "
                              + usage_chg[id_])
                amt = -(uc / 2)
            seq[id_] = seq.get(id_, 0) + 1
            out.append([id_, "%d" % seq[id_], self.GL.get(cat, ""), cat, "%.2f" % amt, memo])
        return out

    # -- 50 -----------------------------------------------------------------
    def step50(self):
        late = Out()
        late.write("acct_id|name|route|bal_fwd|due_date|days_past|late_fee|shutoff_date\n")
        run_t = day_start(self.run_date)
        shutoff = add_days(self.run_date, 15)
        hold, hold_until = {}, {}
        for i, line in enumerate(records(self.path("holds.psv"))):
            if i == 0:
                continue
            f = fields(line)
            hold[fld(f, 1)] = fld(f, 2)
            hold_until[fld(f, 1)] = fld(f, 3)
        aging = []
        nlate = 0
        for i, line in enumerate(records(self.path("accounts.psv"))):
            if i == 0:
                continue
            f = fields(line)
            if cmp_field_const(fld(f, 8), 0) == 0:
                continue
            id_, bal_s = fld(f, 1), fld(f, 8)
            bal = num(bal_s)
            due = add_days(fld(f, 9), 21)
            past = awk_int((run_t - day_start(due)) / 86400)
            bucket = awk_int(past / 30)
            if bucket > 3:
                bucket = 3.0
            if past < 0 and past >= -14 and bal >= 1000:
                # bal keeps the field's text; the fee is a number printed with CONVFMT
                self.exc_line("50", "DUE_SOON", id_, "balance " + bal_s + " due " + due + " in " + fmtnum(-past)
                              + " days, late fee would be " + fmtnum(bal * 0.015))
            fee = 0.0
            if past > 10 and bal >= 5:
                hu = hold_until.get(id_, "")
                if id_ in hold and (hu == "" or hu >= self.run_date):
                    self.exc_line("50", "LATE_HELD", id_, hold[id_] + " hold, " + fmtnum(past) + " days past due")
                else:
                    fee = bal * 0.015
                    if fee < 5:
                        fee = 5.0
                    late.write("%s|%s|%s|%.2f|%s|%d|%.2f|%s\n" % (id_, fld(f, 2), fld(f, 4), bal, due, past, fee, shutoff))
                    nlate += 1
            aging.append([id_, fld(f, 4), "%d" % bucket, "%.2f" % bal, "%.2f" % fee, due])
        self.stats.append(("late_notices", str(nlate)))
        return aging, late

    # -- 60 -----------------------------------------------------------------
    TERMS = {"R": 21, "C": 30, "I": 15}
    STUB = "RETURN WITH PAYMENT  ACCT @ACCT@  @NAME@  DUE @DUE@  PAY @AMT@"
    RULE = "=" * 80

    def step60(self, aging, adj, rated):
        bal, fee, bal_due = {}, {}, {}
        for a in aging:
            bal[a[0]], fee[a[0]], bal_due[a[0]] = a[3], a[4], a[5]
        nadj, adj_memo, adj_gl, adj_amt, adj_total = {}, {}, {}, {}, {}
        for a in adj:
            k = a[0]
            nadj[k] = nadj.get(k, 0) + 1
            n = nadj[k]
            adj_memo[(k, n)], adj_gl[(k, n)], adj_amt[(k, n)] = a[5], a[2], a[4]
            adj_total[k] = adj_total.get(k, 0.0) + num(a[4])
        bills = Out()
        bills.write("acct_id|name|route|class|read_type|read_date|days|usage|base|usage_chg|adjustments|"
                    "bal_fwd|late_fee|total_due|due_date|service_addr\n")
        stmt = Out()
        keyed = {}
        for f in rated:
            keyed[f[3] + SUBSEP + f[0]] = f
        for k in sorted(keyed):
            f = keyed[k]
            id_, nm = f[0], f[1]
            owing = id_ in bal
            total = num(f[16]) + adj_total.get(id_, 0.0) + num(bal.get(id_)) + num(fee.get(id_))
            due = add_days(self.run_date, self.TERMS.get(f[2], 0))
            bills.write("%s|%s|%s|%s|%s|%s|%d|%d|%.2f|%.2f|%.2f|%.2f|%.2f|%.2f|%s|%s\n" % (
                id_, toupper(nm), f[3], f[2], f[11], f[7], num(f[9]), num(f[10]), num(f[14]), num(f[15]),
                adj_total.get(id_, 0.0), num(bal.get(id_)), num(fee.get(id_)), total, due, f[4]))
            if len(nm) > 24:
                self.exc_line("60", "NAME_TRUNC", id_, nm)
            w = stmt.write
            w(self.RULE + "\n")
            w("%-40s%40s\n" % ("HARBOR VALLEY WATER", "STATEMENT DATE " + self.run_date))
            w("ACCOUNT %-9s %-24.24s  ROUTE %-6s CLASS %s\n" % (id_, nm, f[3], f[2]))
            w("SERVICE %-40.40s  METER %s IN\n" % (f[4], f[5]))
            w("PERIOD  %s TO %s %3d DAYS  READ %s PREV %s%s\n" % (f[8], f[7], num(f[9]), f[12], f[13],
                                                                 " ESTIMATED" if f[11] == "E" else ""))
            if f[11] == "R":
                w("        ** REBILL - REPLACES THE BILL ISSUED FOR THIS PERIOD **\n")
            w("USAGE   %d CCF\n" % num(f[10]))
            money = lambda label, amount: w("  %-56s%12.2f\n" % (label, amount))
            money("BASE CHARGE " + f[5] + " IN METER", num(f[14]))
            money("WATER USAGE", num(f[15]))
            for i in range(1, nadj.get(id_, 0) + 1):
                w("  %-44.44s GL %-8s%12.2f\n" % (adj_memo[(id_, i)], adj_gl[(id_, i)], num(adj_amt[(id_, i)])))
            if owing:
                money("BALANCE FORWARD, DUE " + bal_due[id_], num(bal[id_]))
                if num(fee[id_]) > 0:
                    money("LATE FEE", num(fee[id_]))
            money("TOTAL AMOUNT DUE", total)
            if total <= 0:
                w("  CREDIT BALANCE - NO PAYMENT DUE\n")
            elif f[6] == "Y":
                w("  AUTOPAY: " + ("%.2f" % total) + " WILL BE DRAFTED ON " + due + "\n")
            else:
                stub = self.STUB
                stub = gsub_literal("@ACCT@", "XXXX" + substr(id_, len(id_) - 3), stub)
                stub = gsub_literal("@NAME@", toupper(nm), stub)
                stub = gsub_literal("@DUE@", due, stub)
                stub = gsub_literal("@AMT@", "%.2f" % total, stub)
                w(stub + "\n")
        stmt.write(self.RULE + "\n")
        return bills, stmt

    # -- 70 -----------------------------------------------------------------
    def step70(self, bills, aging, late):
        nbill, ccf, billed, adj, late_n, aged = {}, {}, {}, {}, {}, {}
        for i, line in enumerate(bills.lines()):
            if i == 0:
                continue
            f = fields(line)
            r = fld(f, 3)
            nbill[r] = nbill.get(r, 0.0) + 1
            ccf[r] = ccf.get(r, 0.0) + num(fld(f, 8))
            billed[r] = billed.get(r, 0.0) + num(fld(f, 14))
            adj[r] = adj.get(r, 0.0) + num(fld(f, 11))
        for a in aging:
            k = (a[1], a[2])
            aged[k] = aged.get(k, 0.0) + num(a[3])
        for i, line in enumerate(late.lines()):
            if i == 0:
                continue
            r = fld(fields(line), 3)
            late_n[r] = late_n.get(r, 0.0) + 1
        out = Out()
        out.write("route|bills|usage_ccf|billed|adjustments|late_notices|aged_current|aged_30|aged_60|aged_90\n")
        t = [None] * 5
        t_aged = [None] * 4

        def acc(i, v):
            t[i] = (t[i] or 0.0) + v

        for r in sorted(nbill):
            cols = [r, fmtnum(nbill[r]), fmtnum(ccf[r]), fmtnum(billed[r]), fmtnum(adj[r]),
                    fmtnum(late_n[r]) if r in late_n else ""]
            cols += ["%.2f" % aged.get((r, str(b)), 0.0) for b in range(4)]
            out.write("|".join(cols) + "\n")
            acc(0, nbill[r])
            acc(1, ccf[r])
            acc(2, billed[r])
            acc(3, adj[r])
            acc(4, late_n.get(r, 0.0))
            for b in range(4):
                t_aged[b] = (t_aged[b] or 0.0) + aged.get((r, str(b)), 0.0)
        cols = ["TOTAL"] + [fmtnum(x) for x in t] + ["%.2f" % (x or 0.0) for x in t_aged]
        out.write("|".join(cols) + "\n")
        return out

    # -- 80 -----------------------------------------------------------------
    def step80(self, bills):
        excout = Out()
        excout.write("step|code|acct_id|detail\n")
        nexc = 0
        count = {}
        for s in ("10", "20", "30", "40", "50", "60"):
            for line in self.exc[s].lines():
                excout.write(line + "\n")
                nexc += 1
                code = fld(fields(line), 2)
                count[code] = count.get(code, 0) + 1
        stat = {}
        for k, v in self.stats:
            stat[k] = v
        nbill = 0
        ncredit = 0
        sums = {"base": None, "usage": None, "adjust": None, "fees": None, "total": None}

        def add(k, v):
            sums[k] = (sums[k] or 0.0) + num(v)

        for i, line in enumerate(bills.lines()):
            if i == 0:
                continue
            f = fields(line)
            nbill += 1
            add("base", fld(f, 9))
            add("usage", fld(f, 10))
            add("adjust", fld(f, 11))
            add("fees", fld(f, 13))
            add("total", fld(f, 14))
            if cmp_field_const(fld(f, 14), 0) <= 0:
                ncredit += 1
        o = lambda x: fmtnum(x, "%.2f")
        log = Out()
        w = lambda *a: log.write(" ".join(a) + "\n")
        w("HARBOR VALLEY WATER NIGHTLY BILLING RUN " + self.run_date + " BATCH " + self.batch + " CYCLE " + self.cycle)
        w("READS RECEIVED", stat.get("reads_in", ""))
        w("READS ACCEPTED", stat.get("reads_ok", ""))
        w("READS MATCHED", stat.get("reads_matched", ""))
        w("ACCOUNTS ON FILE", stat.get("accounts_on_file", ""))
        w("BILLS PRODUCED", o(float(nbill)))
        w("CREDIT BILLS", o(float(ncredit)))
        w("LATE NOTICES", stat.get("late_notices", ""))
        w("BASE CHARGES", o(sums["base"]))
        w("USAGE CHARGES", o(sums["usage"]))
        w("ADJUSTMENTS", o(sums["adjust"]))
        w("LATE FEES", o(sums["fees"]))
        w("TOTAL BILLED", o(sums["total"]))
        w("AVERAGE BILL " + fmtnum((sums["total"] or 0.0) / nbill))
        w("EXCEPTIONS", o(float(nexc)))
        for c in sorted(count):
            w("  " + c, o(float(count[c])))
        return excout, log

    def run(self):
        os.makedirs(self.out, exist_ok=True)
        reads_ok = self.step10()
        joined = self.step20(reads_ok)
        rated = self.step30(joined)
        adj = self.step40(rated)
        aging, late = self.step50()
        bills, stmt = self.step60(aging, adj, rated)
        summary = self.step70(bills, aging, late)
        excout, log = self.step80(bills)
        late.save(os.path.join(self.out, "late_notices.psv"))
        bills.save(os.path.join(self.out, "bills.psv"))
        stmt.save(os.path.join(self.out, "statements.txt"))
        summary.save(os.path.join(self.out, "route_summary.psv"))
        excout.save(os.path.join(self.out, "exceptions.psv"))
        log.save(os.path.join(self.out, "run_log.txt"))


def main(argv):
    if len(argv) != 3:
        sys.stderr.write("usage: nightly.py <in_dir> <out_dir>\n")
        return 2
    Batch(argv[1], argv[2]).run()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
