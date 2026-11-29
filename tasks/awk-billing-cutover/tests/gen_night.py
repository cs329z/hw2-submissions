"""Deterministic generator for Harbor Valley Water nightly-billing inputs.

generate(seed, run_date, profile) returns (files, tags):
  files  {filename: bytes} for run.txt, accounts.psv, reads.psv, rates.psv,
         adjustments.psv and holds.psv, exactly as DATA_DICTIONARY.md describes;
  tags   which documented situations each account / route / the night exercises.

profile "full" draws from everything the dictionary allows and guarantees each
situation in QUOTAS at least that many times (and due_soon_dst on nights whose run
date falls just before a November change). profile "sample" is the ordinary
June-style night shipped in /app/samples: ASCII names, ids of 4+ digits, no closed
accounts, no Aquatrak CR memos, no LEAKAGE ADJ memos, every REVIEW level set, no
period or balance interval that crosses a DST change, no not-yet-due balances and a
late notice on every route.  Standard library only.
"""

import random
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

LA = ZoneInfo("America/Los_Angeles")

# Hidden-night quotas: every acceptance night contains at least this many of each.
QUOTAS = {
    "latin1_name": 4,          # billed accounts whose name has Latin-1 letters
    "latin1_trunc_bytes": 2,   # <= 24 characters but > 24 bytes
    "latin1_cut_mid_char": 2,  # byte 24 falls inside a two-byte character
    "amp_name": 2,             # '&' in the name, remittance stub printed
    "closed_account_read": 2,  # read for an account missing from accounts.psv
    "cr_credit": 3,            # Aquatrak 12.50CR credit posted on a bill
    "cr_review_mismatch": 2,   # CR amount whose text compares > 500 but value does not
    "cr_void": 2,              # 0.00CR memo on a billed account
    "leakage_adj": 2,          # memo starting with LEAKAGE ADJ on a billed account
    "period_spring_forward": 2,  # billed read period containing the March change
    "due_fall_back": 2,        # bal_date + 21 days crosses the November change (shown)
    "not_yet_due": 2,          # balance forward whose due date is after the run date
    "route_no_late": 2,        # route with bills but no late notice
    "short_id": 2,             # 3-digit account id with a remittance stub
    "leakage_pct_100": 2,      # LEAKAGE ADJ 100 PCT memo on a billed account ("100" < "50" as text)
    "review_empty": 2,         # billed account in the class whose REVIEW amount is empty
    "review_empty_zero_use": 2,  # zero consumption in that class
    "due_soon": 2,             # balance >= 1000.00 falling due in the next 14 days
    # ordinary situations (also in the sample)
    "rollover": 2, "dup_read": 1, "zero_use": 1, "high_use": 2, "estimated": 3,
    "rebill": 2, "no_read": 2, "leak_cap": 1, "large_adj": 1, "adj_no_bill": 1,
    "late_held": 1, "credit_bill": 1, "long_ascii_name": 2, "est_industrial": 1,
    "late_notice": 6, "autopay": 5,
}
# On nights whose run date falls just before a November change (a bill issued 6 days
# ago falls due 14 days ahead across it), these quotas apply as well.
DST_QUOTAS = {
    "due_soon_dst": 2,         # DUE_SOON balance whose due date is across the November change
}
# Situations the sample night never shows. All but the last three have quotas above;
# late_interval_dst (a past-due balance whose interval to the run date spans a DST
# change), bill_due_fall_back (tonight's due date lands across the November change)
# and due_soon_dst depend on the run date, so they occur on some acceptance nights only.
HIDDEN = ["latin1_name", "latin1_trunc_bytes", "latin1_cut_mid_char", "amp_name",
          "closed_account_read", "cr_credit", "cr_review_mismatch", "cr_void",
          "leakage_adj", "period_spring_forward", "due_fall_back", "not_yet_due",
          "route_no_late", "short_id", "leakage_pct_100", "review_empty",
          "review_empty_zero_use", "due_soon",
          "late_interval_dst", "bill_due_fall_back", "due_soon_dst"]

FIRST = ["Maria", "James", "Linda", "Robert", "Patricia", "Michael", "Jennifer", "David",
         "Susan", "Richard", "Karen", "Thomas", "Nancy", "Daniel", "Lisa", "Mark", "Betty",
         "Steven", "Helen", "Paul", "Sandra", "Kevin", "Donna", "Brian", "Carol", "George",
         "Ruth", "Edward", "Sharon", "Ronald", "Anna", "Tim", "Kim", "Lee", "Ana", "Wei",
         "Priya", "Omar", "Grace", "Hector", "Ivy", "Jorge", "Mei", "Raj", "Tasha", "Ugo"]
LAST = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Miller", "Davis", "Wilson",
        "Anderson", "Taylor", "Thomas", "Moore", "Martin", "Jackson", "Thompson", "White",
        "Harris", "Clark", "Lewis", "Robinson", "Walker", "Young", "Allen", "King", "Wright",
        "Scott", "Torres", "Nguyen", "Hill", "Flores", "Green", "Adams", "Nelson", "Baker",
        "Hall", "Rivera", "Campbell", "Mitchell", "Carter", "Roberts", "Okafor", "Tanaka",
        "Fitzgerald-Montgomery", "Vandenberghe", "Kowalczyk", "Abernathy", "Castellanos"]
L1_FIRST = ["José", "Zoë", "Inés", "Renée", "Chloé", "Jürgen", "Søren", "Ramón", "Mónica",
            "Agnès", "Björn", "François", "Hélène", "Iñigo", "Joaquín", "Noël", "Raúl",
            "Sébastien", "Zoé", "Åsa", "Øystein", "Thérèse", "André", "Dörte", "Lúcia"]
L1_LAST = ["Ñúñez", "Müller", "Gonçalves", "Pérez", "Björk", "Løvaas", "García", "Dubé",
           "Peña", "Gómez", "Strauß", "Lefèvre", "Jiménez", "Östlund", "Côté", "Fernández",
           "Ibáñez", "Brontë", "Çelik", "Sánchez-Peñalosa", "Gutiérrez", "Håkansson", "Nóbrega"]
BIZ = ["Harbor Feed", "Bayside Dental", "Northgate Laundromat", "Pier 9 Seafood", "Valley Auto Body",
       "Cypress Point Apartments", "Marina Car Wash", "Sunrise Bakery", "Westside Fitness",
       "Coastal Cold Storage", "Oak Hill Nursery", "Delta Brewing", "Lighthouse Motel",
       "Riverside Self Storage", "Golden State Dry Cleaners", "Tidewater Hydroponics"]
AMP_BIZ = ["Ruiz & Sons Plumbing", "Chen & Park LLP", "Bell & Howell Printing", "Smith & Daughters",
           "Ortiz & Ortiz", "Lee & Lee Market", "Baker & Co", "Hart & Soul Cafe", "Mills & Ng CPA",
           "Pike & Reel Tackle", "Stone & Vine Winery", "Rose & Thorn Florist"]
IND = ["Harbor Valley Cannery", "Pacific Concrete Products", "Westbay Paper Mill",
       "Delta Ice Works", "Marston Textile Dyeing", "Bayview Bottling Plant",
       "Sierra Poultry Processing", "Golden Gate Plating Co"]
STREETS = ["Oak St", "Harbor Blvd", "Main St", "Pine Ave", "Bayview Dr", "Elm St", "Cedar Ln",
           "Marina Way", "Seacliff Rd", "Mission St", "Wharf Rd", "Lighthouse Ave", "Kelp Ct",
           "W Harbor View Blvd", "Old Cannery Row", "N Embarcadero Frontage Rd", "Ocean Ave"]
UNITS = ["", "", "", "", " Apt 4", " Apt 12B", " Unit 1203", " Ste 200", " Bldg C Unit 14", " #7"]
SIZES = {"R": [("5/8", 75), ("3/4", 20), ("1", 5)],
         "C": [("1", 30), ("1.5", 30), ("2", 30), ("3", 10)],
         "I": [("3", 30), ("4", 40), ("6", 30)]}
WIDE = {"3", "4", "6"}            # 7-digit registers
CSR = ["CSR03", "CSR07", "CSR11", "CSR14", "CSR22", "CSR31", "BILL02", "COLL05"]
AQT = ["AQT01", "AQT02"]


def ts(d):
    """Seconds since the epoch at local midnight (what gawk's mktime returns)."""
    return int(datetime(d.year, d.month, d.day, tzinfo=LA).timestamp())


def awk_days(d1, d0):
    return int((ts(d1) - ts(d0)) / 86400)


def awk_add_days(d, n):
    return datetime.fromtimestamp(ts(d) + n * 86400, LA).date()


def awk_past_due(run, bal_date):
    """(due date, days past due as 50_due.awk computes it) for a balance issued on bal_date."""
    due = awk_add_days(bal_date, 21)
    return due, awk_days(run, due)


def dst_changes(lo, hi):
    """(spring_forward_days, fall_back_days) between lo and hi inclusive."""
    sf, fb = [], []
    d = lo
    prev = datetime(d.year, d.month, d.day, 12, tzinfo=LA).utcoffset()
    while d < hi:
        d += timedelta(days=1)
        off = datetime(d.year, d.month, d.day, 12, tzinfo=LA).utcoffset()
        if off > prev:
            sf.append(d)
        elif off < prev:
            fb.append(d)
        prev = off
    return sf, fb


def latin1_ok(s):
    return any(ord(ch) > 127 for ch in s)


class Night:
    def __init__(self, seed, run_date, profile="full"):
        assert profile in ("full", "sample")
        self.r = random.Random(seed)
        self.seed = seed
        self.run = run_date
        self.full = profile == "full"
        self.ids = set()
        self.sf, self.fb = dst_changes(run_date - timedelta(days=430), run_date + timedelta(days=45))
        self.review_empty = None
        self.dst_quotas = {}

    # ---------------------------------------------------------------- helpers
    def money(self, lo, hi):
        return "%.2f" % (self.r.randint(round(lo * 100), round(hi * 100)) / 100)

    def new_id(self, kind="normal"):
        r = self.r
        while True:
            if kind == "short3":
                v = r.randint(100, 999)
            elif kind == "short":
                v = r.choice([r.randint(1, 9), r.randint(10, 99), r.randint(100, 999), r.randint(100, 999)])
            elif kind == "four" or r.random() < 0.04:
                v = r.randint(1000, 9999)
            else:
                v = r.choice([r.randint(10000, 99999), r.randint(100000, 999999),
                              r.randint(1000000, 9999999), r.randint(10000000, 99999999)])
            s = str(v)
            if s not in self.ids:
                self.ids.add(s)
                return s

    def ascii_name(self, cls):
        r = self.r
        if cls == "I":
            return r.choice(IND)
        if cls == "C":
            return r.choice(BIZ)
        n = r.choice(FIRST) + " " + r.choice(LAST)
        if r.random() < 0.15:
            n = r.choice(FIRST) + " " + chr(65 + r.randrange(26)) + ". " + r.choice(LAST)
        if r.random() < 0.08:
            n = n + " & " + r.choice(FIRST) if self.full else n + " and " + r.choice(FIRST)
        return n[:40]

    def latin1_name(self, kind="plain"):
        r = self.r
        for _ in range(5000):
            parts = [r.choice(L1_FIRST + FIRST[:10]), r.choice(L1_LAST + LAST[:8])]
            if r.random() < 0.5:
                parts.append(r.choice(L1_LAST + LAST))
            n = " ".join(parts)
            b = n.encode("utf-8")
            if not latin1_ok(n) or len(b) > 40:
                continue
            if kind == "plain" and len(b) <= 24:
                return n
            if kind == "trunc_bytes" and len(n) <= 24 < len(b):
                return n
            if kind == "cut_mid" and len(b) > 24 and 0xC2 <= b[23] <= 0xDF:
                return n
            if kind == "any":
                return n
        raise RuntimeError("no latin1 name for " + kind)

    def address(self, long_ok=True):
        r = self.r
        for _ in range(100):
            a = "%d %s%s" % (r.randint(1, 99999), r.choice(STREETS), r.choice(UNITS))
            if len(a) <= 40 and (long_ok or len(a) < 30):
                return a
        return "1 Main St"

    def size(self, cls):
        opts = SIZES[cls]
        return self.r.choices([s for s, _ in opts], [w for _, w in opts])[0]

    # ---------------------------------------------------------------- build
    def build(self):
        r = self.r
        full = self.full
        run = self.run
        n_acct = r.randint(200, 400) if full else 300
        n_routes = r.randint(7, 14) if full else 10
        if full:
            route_nums = r.sample(range(1, 1000), n_routes)
        else:
            route_nums = r.sample(range(10, 100), n_routes)
        routes = ["RT%d" % x for x in route_nums]
        quiet = set(routes[:2]) if full else set()      # routes without late notices
        self.routes = routes
        self.quiet = quiet

        accts = []
        for _ in range(n_acct):
            cls = r.choices("RCI", [80, 16, 4])[0]
            a = {"cls": cls, "route": r.choice(routes), "autopay": "Y" if r.random() < 0.25 else "N",
                 "force": set(), "read": True, "adj_ok": True}
            a["id"] = self.new_id("short" if (full and r.random() < 0.03) else "normal")
            if full and r.random() < 0.10:
                a["name"] = self.latin1_name("any")
            else:
                a["name"] = self.ascii_name(cls)
            a["addr"] = self.address(long_ok=True)
            a["size"] = self.size(cls)
            accts.append(a)

        # ensure the hidden quotas with dedicated accounts
        def pick(cond=lambda a: True):
            cands = [a for a in accts if not a["force"] and cond(a)]
            a = r.choice(cands)
            return a

        if full:
            for kind, k in (("plain", 4), ("trunc_bytes", 3), ("cut_mid", 3)):
                for _ in range(k):
                    a = pick()
                    a["name"] = self.latin1_name(kind)
                    a["force"].add("latin1")
            for _ in range(3):
                a = pick()
                a["cls"] = "C"
                a["size"] = self.size("C")
                a["name"] = r.choice(AMP_BIZ)
                a["autopay"] = "N"
                a["adj_ok"] = False
                a["force"].add("amp")
            for _ in range(3):
                a = pick(lambda a: a["cls"] == "R")
                self.ids.discard(a["id"])
                a["id"] = self.new_id("short3")
                a["autopay"] = "N"
                a["adj_ok"] = False
                a["force"].add("short")
        # long ASCII names (visible)
        for _ in range(3):
            a = pick(lambda a: a["cls"] == "R")
            a["name"] = r.choice(FIRST) + " " + r.choice(["Fitzgerald-Montgomery", "Vandenberghe-Castellanos",
                                                          "Abernathy-Kowalczyk"])
            a["force"].add("longname")

        # balances forward
        for a in accts:
            a["bal"], a["bal_date"] = "0.00", ""
            if r.random() < 0.32:
                self.set_balance(a)
        if full:
            # due date crosses the November change: bal_date in [fb-20, fb]
            fbs = [d for d in self.fb if run - timedelta(days=399) <= d < run]
            fb = r.choice(fbs)
            for _ in range(3):
                a = pick()
                a["bal"] = self.money(20, 400)
                back = r.randint(0, min(20, 400 - (run - fb).days))
                a["bal_date"] = (fb - timedelta(days=back)).isoformat()
                a["force"].add("due_fb")
                a["no_hold"] = True
            for _ in range(3):
                a = pick()
                a["bal"] = self.money(10, 300)
                a["bal_date"] = (run - timedelta(days=r.randint(1, 20))).isoformat()
                a["force"].add("nyd")
            # large commercial / industrial balances falling due in the next 14 days
            # (DUE_SOON): one of 10000.00 or more with cents, one in whole dollars
            soon = [k for k in range(7, 21) if -14 <= awk_past_due(run, run - timedelta(days=k))[1] < 0]
            for bal in ("%d.%02d" % (r.randint(10000, 59999), r.randint(1, 99)),
                        "%d.00" % r.randint(1000, 9999)):
                a = pick(lambda a: a["cls"] in ("C", "I"))
                a["bal"] = bal
                a["bal_date"] = (run - timedelta(days=r.choice(soon))).isoformat()
                a["force"].add("due_soon")
                a["no_hold"] = True
            # just before a November change: a bill issued 6 days ago falls due across it,
            # where int() of the day difference gives -14 (floor would give -15), and another
            # due date in the window that is also across the change (when the change is 13
            # days ahead, only a 6-day-old bill gets there)
            fb_soon = [d for d in self.fb if run < d <= run + timedelta(days=15)]
            due6, past6 = awk_past_due(run, run - timedelta(days=6))
            if fb_soon and past6 == -14 and (ts(run) - ts(due6)) // 86400 == -15:
                self.dst_quotas = dict(DST_QUOTAS)
                across = [k for k in range(7, 21)
                          if -14 <= awk_past_due(run, run - timedelta(days=k))[1] < 0
                          and awk_past_due(run, run - timedelta(days=k))[0] > fb_soon[0]]
                for k in (6, r.choice(across) if across else 6):
                    a = pick(lambda a: a["cls"] in ("C", "I"))
                    a["bal"] = self.money(1000, 9999) if r.random() < 0.7 else self.money(10000, 60000)
                    a["bal_date"] = (run - timedelta(days=k)).isoformat()
                    a["force"].add("due_soon")
                    a["no_hold"] = True
            # late-notice interval with a spring-forward but no fall-back (only possible
            # between the March and November changes)
            sf_before = [d for d in self.sf if d <= run]
            fb_before = [d for d in self.fb if d <= run]
            if sf_before and (not fb_before or sf_before[-1] > fb_before[-1]):
                lo = (fb_before[-1] if fb_before else run - timedelta(days=400)) + timedelta(days=2)
                hi = min(sf_before[-1] - timedelta(days=1), run - timedelta(days=12))
                lo = max(lo, run - timedelta(days=379))
                if lo <= hi:
                    for _ in range(3):
                        a = pick()
                        due = lo + timedelta(days=r.randint(0, (hi - lo).days))
                        a["bal"] = self.money(20, 600)
                        a["bal_date"] = (due - timedelta(days=21)).isoformat()
                        a["force"].add("late_dst")
                        a["no_hold"] = True
        # quiet routes: nothing late (only not-yet-due or tiny balances)
        for a in accts:
            if a["route"] in quiet and a["bal"] != "0.00":
                if "due_soon" in a["force"]:      # not yet due: no late notice either
                    continue
                if "due_fb" in a["force"] or "late_dst" in a["force"]:
                    a["route"] = r.choice([x for x in routes if x not in quiet])
                    continue
                if r.random() < 0.5:
                    a["bal_date"] = (run - timedelta(days=r.randint(1, 30))).isoformat()
                else:
                    a["bal"] = self.money(0.5, 4.99)
        self.accts = accts
        self.by_id = {a["id"]: a for a in accts}

        rates = self.make_rates()
        if full:
            self.zero_use_in(self.review_empty)
        reads, closed_ids = self.make_reads()
        holds = self.make_holds()
        adjs = self.make_adjustments(reads)

        files = {
            "run.txt": ("run_date=%s\nbatch=%d\ncycle=%02d\n" % (run.isoformat(), r.randint(10000, 99999),
                                                               r.randint(1, 20))).encode(),
            "accounts.psv": self.psv(["acct_id", "name", "class", "route", "service_addr", "meter_size",
                                      "autopay", "bal_fwd", "bal_date"],
                                     [[a["id"], a["name"], a["cls"], a["route"], a["addr"], a["size"],
                                       a["autopay"], a["bal"], a["bal_date"]] for a in self.account_order()]),
            "reads.psv": self.psv(["acct_id", "read_date", "prev_date", "reading", "prev_reading", "read_type"],
                                  reads),
            "rates.psv": self.psv(["kind", "code", "tier", "upto", "amount"], rates),
            "adjustments.psv": self.psv(["acct_id", "amount", "memo", "entered_by"], adjs),
            "holds.psv": self.psv(["acct_id", "hold_code", "hold_until"], holds),
        }
        tags = self.analyze(reads, closed_ids, adjs, holds, rates)
        return files, tags

    def account_order(self):
        order = sorted(self.accts, key=lambda a: (a["route"], a["walk"] if "walk" in a else 0))
        return order

    def set_balance(self, a):
        r = self.r
        run = self.run
        if a["cls"] == "R":
            bal = self.money(0.5, 4.99) if r.random() < 0.08 else self.money(5, 450)
        elif a["cls"] == "C":
            bal = self.money(40, 3500)
        else:
            bal = self.money(400, 60000)
        if self.full:
            x = r.random()
            if x < 0.15:
                age = r.randint(1, 20)          # not yet due
            elif x < 0.55:
                age = r.randint(21, 60)
            else:
                age = r.randint(61, 400)
        else:
            age = r.randint(33, 117)
        a["bal"] = bal
        a["bal_date"] = (run - timedelta(days=age)).isoformat()

    def make_rates(self):
        r = self.r
        rows = []
        base = {"5/8": (17, 22), "3/4": (22, 28), "1": (30, 40), "1.5": (55, 70), "2": (85, 110),
                "3": (160, 210), "4": (260, 330), "6": (520, 660)}
        for s, (lo, hi) in base.items():
            rows.append(["BASE", s, "", "", self.money(lo, hi)])
        def p(lo, hi):
            return "%.4f" % (r.randint(int(lo * 10000), int(hi * 10000)) / 10000)
        rows += [["TIER", "R", "1", "6", p(3.2, 4.2)],
                 ["TIER", "R", "2", str(r.randint(16, 24)), p(4.3, 5.4)],
                 ["TIER", "R", "3", "999999", p(5.8, 7.4)],
                 ["TIER", "C", "1", str(r.randint(80, 150)), p(3.9, 4.6)],
                 ["TIER", "C", "2", "999999", p(4.7, 5.6)],
                 ["TIER", "I", "1", "999999", p(3.4, 4.4)]]
        rows += [["REVIEW", "R", "", "", r.choice(["2", "2.5", "3"])],
                 ["REVIEW", "C", "", "", r.choice(["25", "30"])],
                 ["REVIEW", "I", "", "", r.choice(["2000", "2500"])]]
        self.review = {"R": float(rows[-3][4]), "C": float(rows[-2][4]), "I": float(rows[-1][4])}
        if self.full:
            # Rates is revising one class's level: REVIEW|C||| (awk then compares every
            # average with "" as text, so every bill in that class is above it)
            cls = "C" if r.random() < 0.75 else "I"
            for row in rows:
                if row[0] == "REVIEW" and row[1] == cls:
                    row[4] = ""
            self.review_empty = cls
            self.review[cls] = float("-inf")
        return rows

    def zero_use_in(self, cls):
        """Zero consumption (vacant premises) on 2-3 accounts of the given class."""
        r = self.r
        k = r.randint(2, 3)
        cands = [a for a in self.accts if not a["force"] and a["cls"] == cls]
        while len(cands) < k:
            a = r.choice([a for a in self.accts if not a["force"] and a["cls"] == "R"])
            a["cls"] = cls
            a["size"] = self.size(cls)
            a["name"] = self.ascii_name(cls)
            cands.append(a)
        for a in r.sample(cands, k):
            a["zero"] = True
            a["force"].add("zero")

    def period(self, a, kind):
        """(read_date, prev_date) for a read of the given kind."""
        r = self.r
        run = self.run
        if kind == "rebill_sf":
            sfs = [d for d in self.sf if run - timedelta(days=399) <= d <= run - timedelta(days=31)]
            if not sfs:                 # the March change is too recent: ordinary reads cross it
                return self.period(a, "R")
            sf = r.choice(sfs)
            read = sf + timedelta(days=r.randint(1, min(20, (run - sf).days - 30)))
            prev = read - timedelta(days=r.randint(25, 35))
            if prev > sf:
                prev = sf - timedelta(days=r.randint(0, 3))
            return read, prev
        if kind == "R":
            for _ in range(200):
                read = run - timedelta(days=r.randint(30, 400))
                prev = read - timedelta(days=r.randint(25, 35))
                if self.full or awk_days(read, prev) == (read - prev).days:
                    return read, prev
            raise RuntimeError("no rebill period")
        read = run - timedelta(days=r.randint(1, 5))
        prev = read - timedelta(days=r.randint(25, 35))
        return read, prev

    def make_reads(self):
        r = self.r
        full = self.full
        accts = self.accts
        # account walk order within the route (the handheld uploads in walk order)
        for a in accts:
            a["walk"] = r.random()
        no_read = r.sample([a for a in accts if not a["force"]], max(2, len(accts) // 25))
        for a in no_read:
            a["read"] = False
        sf_rebills = []
        if full:
            sf_rebills = r.sample([a for a in accts if a["read"] and not a["force"]], 3)
        lines = []
        est_ind = False
        for a in sorted(accts, key=lambda a: (a["route"], a["walk"])):
            if not a["read"]:
                continue
            kind = "A"
            x = r.random()
            if a in sf_rebills:
                kind = "rebill_sf"
            elif x < 0.04:
                kind = "R"
            elif x < 0.16:
                kind = "E"
            if a["cls"] == "I" and not est_ind and kind == "A":
                kind, est_ind = "E", True
            read, prev = self.period(a, kind)
            rtype = "R" if kind in ("R", "rebill_sf") else kind
            width = 7 if a["size"] in WIDE else 5
            days = (read - prev).days
            if a["cls"] == "R":
                perday = r.choice([0.0] * 1 + [r.uniform(0.05, 1.2)] * 30 + [r.uniform(1.2, 4.0)] * 4)
            elif a["cls"] == "C":
                perday = r.uniform(1, 45)
            else:
                perday = r.uniform(80, 1500)
            if a.get("zero"):
                perday = 0.0
            usage = int(round(perday * days))
            if r.random() < 0.03 or (usage and len(lines) % 97 == 5):
                prevr = 10 ** width - r.randint(1, max(2, usage))      # forces a rollover
            else:
                prevr = r.randint(0, 10 ** width - 1)
            cur = (prevr + usage) % (10 ** width)
            a["usage"] = usage
            a["period"] = (read, prev)
            a["rtype"] = rtype
            lines.append([a["id"], read.isoformat(), prev.isoformat(), "%0*d" % (width, cur),
                          "%0*d" % (width, prevr), rtype])
        # duplicate reads: a second upload of a meter later in the file
        for _ in range(r.randint(1, 3)):
            src = r.choice(lines[: len(lines) // 2])
            dup = list(src)
            d = date.fromisoformat(dup[1]) + timedelta(days=1)
            if r.random() < 0.5 and d < self.run:
                dup[1] = d.isoformat()
            lines.insert(r.randint(len(lines) // 2, len(lines)), dup)
        closed = []
        if full:
            for _ in range(r.randint(2, 5)):
                cid = self.new_id("normal" if r.random() < 0.8 else "short")
                read = self.run - timedelta(days=r.randint(1, 5))
                prev = read - timedelta(days=r.randint(25, 35))
                prevr = r.randint(0, 99000)
                closed.append(cid)
                lines.insert(r.randint(0, len(lines)), [cid, read.isoformat(), prev.isoformat(),
                                                        "%05d" % (prevr + r.randint(0, 900)), "%05d" % prevr,
                                                        r.choice("AAE")])
        return lines, closed

    def make_holds(self):
        r = self.r
        rows = []
        if r.random() < 0.15:
            return rows                     # header only
        owing = [a for a in self.accts if a["bal"] != "0.00" and not a.get("no_hold")
                 and not a["force"] & {"amp", "short"}]
        for a in r.sample(owing, min(len(owing), r.randint(3, 9))):
            x = r.random()
            if x < 0.3:
                until = ""
            elif x < 0.75:
                until = (self.run + timedelta(days=r.randint(0, 60))).isoformat()
            else:
                until = (self.run - timedelta(days=r.randint(1, 60))).isoformat()
            rows.append([a["id"], r.choice(["DISPUTE", "BANKRUPTCY", "MEDICAL", "PAYPLAN"]), until])
        others = [a for a in self.accts if a["bal"] == "0.00"]
        for a in r.sample(others, min(len(others), r.randint(0, 2))):
            rows.append([a["id"], "PAYPLAN", (self.run + timedelta(days=r.randint(1, 90))).isoformat()])
        return rows

    def make_adjustments(self, reads):
        r = self.r
        full = self.full
        billed = []
        seen = set()
        for line in reads:
            if line[0] in seen or line[0] not in self.by_id:
                continue
            seen.add(line[0])
            billed.append(self.by_id[line[0]])
        ok = [a for a in billed if a["adj_ok"]]
        rows = []

        def memo(cat):
            if cat == "LEAK":
                return r.choice(["LEAK CREDIT %02d/%02d" % (r.randint(1, 12), r.randint(24, 26)),
                                 "LEAK ADJ PER RULE 7.3", "LEAK REPAIRED - CREDIT"])
            if cat == "LEAKAGE ADJ":
                return r.choice(["LEAKAGE ADJ PROGRAM %d" % r.randint(2015, 2026),
                                 "LEAKAGE ADJ %d PCT" % (5 * r.randint(2, 20)),
                                 "LEAKAGE ADJ - PLUMBER INVOICE"])
            if cat == "WAIVE":
                return r.choice(["WAIVE LATE FEE", "WAIVE RECONNECT FEE", "WAIVED NSF FEE"])
            if cat == "METER SWAP":
                return r.choice(["METER SWAP CREDIT", "METER SWAP FINAL READ", "METER SWAP ADJ"])
            return r.choice(["BILLING ADJ TKT-%d" % r.randint(1000, 9999), "ADJ PER SUPERVISOR",
                             "COURTESY CREDIT", "RETURNED CHECK FEE", "PRIOR READ CORRECTION"])

        def amount(fmt, lo, hi):
            v = self.money(lo, hi)
            if fmt == "CR":
                return v + "CR"
            if fmt == "-":
                return "-" + v
            return v

        cats = ["LEAK", "WAIVE", "METER SWAP", "ADJ", "ADJ"] + (["LEAKAGE ADJ"] if full else [])
        for a in r.sample(ok, len(ok) // 8):
            for _ in range(r.choice([1, 1, 1, 2])):
                cat = r.choice(cats)
                fmt = r.choices(["+", "-", "CR"], [35, 45, 20 if full else 0])[0]
                if cat in ("LEAK", "LEAKAGE ADJ", "WAIVE"):
                    fmt = "CR" if (full and r.random() < 0.3) else "-"
                hi = 900 if r.random() < 0.1 else 180
                rows.append([a["id"], amount(fmt, 2, hi), memo(cat), r.choice(AQT if fmt == "CR" else CSR)])
        # voids
        for a in r.sample(ok, 2):
            rows.append([a["id"], "0.00", memo("ADJ"), r.choice(CSR)])
        # leak credit big enough to be capped, large plain charge, credit bill
        a = r.choice(ok)
        rows.append([a["id"], "-" + self.money(400, 900), memo("LEAK"), r.choice(CSR)])
        a = r.choice(ok)
        rows.append([a["id"], self.money(501, 1500), memo("ADJ"), r.choice(CSR)])
        a = r.choice([x for x in ok if x["cls"] == "R"])
        rows.append([a["id"], "-" + self.money(600, 900), "COURTESY CREDIT", r.choice(CSR)])
        # memos for accounts that are not billed tonight
        nb = [a for a in self.accts if not a["read"]]
        for a in r.sample(nb, min(len(nb), r.randint(1, 3))):
            rows.append([a["id"], self.money(5, 80), memo("ADJ"), r.choice(CSR)])
        if full:
            for _ in range(2):
                rows.append([r.choice(ok)["id"], "0.00CR", memo(r.choice(["ADJ", "LEAK"])), r.choice(AQT)])
            for _ in range(2):
                rows.append([r.choice(ok)["id"], "%d.%02dCR" % (r.randint(5, 9) * 10 + r.randint(0, 9),
                                                                r.randint(0, 99)), memo("ADJ"), r.choice(AQT)])
            rows.append([r.choice(ok)["id"], self.money(1000, 1900) + "CR", memo("METER SWAP"), r.choice(AQT)])
            for _ in range(2):
                rows.append([r.choice(ok)["id"], "-" + self.money(5, 120), memo("LEAKAGE ADJ"), r.choice(CSR)])
            for _ in range(2):
                rows.append([r.choice(ok)["id"], self.money(3, 90) + "CR", memo("WAIVE"), r.choice(AQT)])
            # programme memos forgiving 100 PCT, 55-95 PCT and 50 PCT or less of a leak;
            # one of the 55-95 ones keyed on the Aquatrak terminal
            pcts = [100, 100, 5 * r.randint(11, 19), 5 * r.randint(11, 19), 5 * r.randint(2, 10)]
            cr_at = r.choice([2, 3])
            for j, (a, pct) in enumerate(zip(r.sample(ok, len(pcts)), pcts)):
                if j == cr_at:
                    rows.append([a["id"], self.money(5, 120) + "CR", "LEAKAGE ADJ %d PCT" % pct, r.choice(AQT)])
                else:
                    rows.append([a["id"], "-" + self.money(5, 120), "LEAKAGE ADJ %d PCT" % pct, r.choice(CSR)])
        r.shuffle(rows)
        return rows

    @staticmethod
    def psv(header, rows):
        out = ["|".join(header)] + ["|".join(row) for row in rows]
        return ("\n".join(out) + "\n").encode("utf-8")

    # ---------------------------------------------------------------- tags
    def analyze(self, reads, closed_ids, adjs, holds, rates):
        """Tag every account / route with the documented situations it exercises."""
        run = self.run
        acct = {}
        route = {}
        night = []

        def tag(i, t):
            acct.setdefault(i, [])
            if t not in acct[i]:
                acct[i].append(t)

        first = {}
        for line in reads:
            i = line[0]
            if i in first:
                tag(i, "dup_read")
                continue
            first[i] = line
        billed = {}
        for i, line in first.items():
            if i not in self.by_id:
                tag(i, "closed_account_read")
                continue
            billed[i] = line
        for a in self.accts:
            i = a["id"]
            if i not in billed:
                tag(i, "no_read")
        hold = {h[0]: h for h in holds}
        tier_r = {}
        for row in rates:
            if row[0] == "TIER":
                tier_r.setdefault(row[1], []).append((float(row[3]), float(row[4])))
        usage_chg = {}
        for i, line in billed.items():
            a = self.by_id[i]
            read, prev = date.fromisoformat(line[1]), date.fromisoformat(line[2])
            cur, prv = int(line[3]), int(line[4])
            days = awk_days(read, prev)
            if days != (read - prev).days:
                tag(i, "period_spring_forward")
            usage = cur - prv if cur >= prv else cur + 10 ** len(line[4]) - prv
            if cur < prv:
                tag(i, "rollover")
            if usage == 0:
                tag(i, "zero_use")
            if a["cls"] == self.review_empty:
                tag(i, "review_empty")
                if usage == 0:
                    tag(i, "review_empty_zero_use")
            if usage / days > self.review[a["cls"]]:
                tag(i, "high_use")
            if line[5] == "E":
                tag(i, "estimated")
                if a["cls"] == "I":
                    tag(i, "est_industrial")
            if line[5] == "R":
                tag(i, "rebill")
            charge, done = 0.0, 0.0
            for top, price in tier_r[a["cls"]]:
                if usage <= done:
                    break
                t = top * days / 30
                q = (usage if usage < t else t) - done
                charge += q * price
                done += q
            usage_chg[i] = float("%.2f" % charge)
            n = a["name"]
            if latin1_ok(n):
                tag(i, "latin1_name")
                b = n.encode()
                if len(n) <= 24 < len(b):
                    tag(i, "latin1_trunc_bytes")
                if len(b) > 24 and 0xC2 <= b[23] <= 0xDF:
                    tag(i, "latin1_cut_mid_char")
            elif len(n) > 24:
                tag(i, "long_ascii_name")
            if a["autopay"] == "Y":
                tag(i, "autopay")
        adj_tot = {}
        for row in adjs:
            i, amt, memo = row[0], row[1], row[2]
            if i not in billed:
                tag(i, "adj_no_bill")
                continue
            v = float(amt[:-2]) if amt.endswith("CR") else float(amt)
            if amt.endswith("CR"):
                v = -v
                if amt == "0.00CR":
                    tag(i, "cr_void")
                else:
                    tag(i, "cr_credit")
                    if (amt > "500") != (abs(v) > 500):
                        tag(i, "cr_review_mismatch")
            elif v == 0:
                continue
            elif v > 500:
                tag(i, "large_adj")
            if memo.startswith("LEAKAGE ADJ"):
                tag(i, "leakage_adj")
                if v != 0 and " 100 PCT" in memo:
                    tag(i, "leakage_pct_100")
            elif memo.startswith("LEAK") and -v > usage_chg[i] / 2:
                tag(i, "leak_cap")
                v = -usage_chg[i] / 2
            adj_tot[i] = adj_tot.get(i, 0.0) + v
        late_routes = set()
        for a in self.accts:
            i = a["id"]
            if a["bal"] == "0.00":
                continue
            bd = date.fromisoformat(a["bal_date"])
            due = awk_add_days(bd, 21)
            shown = i in billed
            if due != bd + timedelta(days=21):
                if shown:
                    tag(i, "due_fall_back")
            past = awk_days(run, due)
            bal = float(a["bal"])
            if past < 0:
                tag(i, "not_yet_due")
                rt_tags = route.setdefault(a["route"], [])
                if "route_has_not_yet_due" not in rt_tags:
                    rt_tags.append("route_has_not_yet_due")
                if past >= -14 and bal >= 1000:
                    tag(i, "due_soon")
                    if (ts(run) - ts(due)) % 86400:
                        tag(i, "due_soon_dst")
            if past > 10 and bal >= 5:
                h = hold.get(i)
                if h and (h[2] == "" or h[2] >= run.isoformat()):
                    tag(i, "late_held")
                else:
                    tag(i, "late_notice")
                    late_routes.add(a["route"])
                    if due != bd + timedelta(days=21) and not shown:
                        tag(i, "due_fall_back")
                    if past != (run - due).days:
                        tag(i, "late_interval_dst")
        billed_routes = sorted({self.by_id[i]["route"] for i in billed})
        for rt in billed_routes:
            if rt not in late_routes:
                route.setdefault(rt, []).insert(0, "route_no_late")
        terms = {"R": 21, "C": 30, "I": 15}
        for i in billed:
            a = self.by_id[i]
            total = adj_tot.get(i, 0.0) + usage_chg[i] + 1 + float(a["bal"])
            if total <= 0.5:
                tag(i, "credit_bill")
            elif a["autopay"] == "N":
                if "&" in a["name"]:
                    tag(i, "amp_name")
                if len(i) == 3:
                    tag(i, "short_id")
        for c, n in terms.items():
            if awk_add_days(run, n) != run + timedelta(days=n):
                night.append("bill_due_fall_back")
                break
        return {"acct": acct, "route": route, "night": night}


def count_situations(tags):
    counts = {}
    for lst in list(tags["acct"].values()) + list(tags["route"].values()):
        for t in lst:
            counts[t] = counts.get(t, 0) + 1
    for t in tags["night"]:
        counts[t] = counts.get(t, 0) + 1
    return counts


def generate(seed, run_date, profile="full"):
    """Build one night; for the full profile retry (deterministically) until every quota holds."""
    short = []
    for attempt in range(50):
        night = Night(seed * 1000 + attempt, run_date, profile)
        files, tags = night.build()
        counts = count_situations(tags)
        if profile != "full":
            short = [t for t in HIDDEN if counts.get(t)]
        else:
            short = [t for t, q in list(QUOTAS.items()) + list(night.dst_quotas.items())
                     if counts.get(t, 0) < q]
        if not short:
            return files, tags
    raise RuntimeError("could not satisfy the %s profile for seed %d: %s" % (profile, seed, short))


def write_night(path, files):
    import os
    os.makedirs(path, exist_ok=True)
    for name, data in files.items():
        with open(os.path.join(path, name), "wb") as f:
            f.write(data)


if __name__ == "__main__":
    import sys
    seed, run, out = int(sys.argv[1]), date.fromisoformat(sys.argv[2]), sys.argv[3]
    prof = sys.argv[4] if len(sys.argv) > 4 else "full"
    files, tags = generate(seed, run, prof)
    write_night(out, files)
    print(sorted(count_situations(tags).items()))
