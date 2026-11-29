"""Deterministic generator of card decks for GAGRED.

Every deck stays inside the envelope described in the task instruction:
80-column card images, numeric fields made of blanks, digits, an optional
sign and an optional decimal point, cards in any order and in any number.
"""

import random
import string

FLAGS_CLEAN = ["G"] * 16 + ["E"] * 3 + ["B"]
FLAGS_ODD = ["G", "G", "E", "E", "B", " ", "e", "b", "X", "Q"]
TITLES = ["SPRING RUNOFF SURVEY", "LOWER BASIN WEEKLY", "FLOOD WATCH", "ANNUAL RECHECK 1986",
          "DISTRICT 4 GAUGES", "CANAL INTAKE STUDY", "", "TEST DECK"]
NAMES = ["MILL CREEK", "NORTH FORK", "DRY GULCH", "CEDAR BRIDGE", "LOWER WEIR", "EAST CANAL",
         "OLD FERRY", "STONE DAM", "WILLOW BEND", "SALT FLAT", "BEAR HOLLOW", "PINE RAPIDS",
         "UPPER LOCK", "ASH GROVE", "TWIN FALLS", "RED BLUFF", "", "GAUGE 7"]


def punch_real(rng, val, w, d, styles):
    """Punch a real number into a w-column field in one of several styles."""
    style = rng.choice(styles)
    plain = f"{val:.{d}f}"
    if style == "nopt":  # implied decimal point
        s = str(int(round(val * 10 ** d)))
    elif style == "short":  # trailing zeros dropped: 12.50 -> 12.5, 3.00 -> 3.
        s = plain.rstrip("0")
    elif style == "lead":  # leading zero dropped: 0.50 -> .50
        s = plain
        if s.startswith("0."):
            s = s[1:]
        elif s.startswith("-0."):
            s = "-" + s[2:]
    elif style == "plus" and not plain.startswith("-"):
        s = "+" + plain
    else:
        s = plain
    if len(s) > w:
        s = plain
    if len(s) > w:
        raise ValueError(f"{val} does not fit F{w}.{d}")
    if style == "left" or (style in ("nopt", "short") and rng.random() < 0.2):
        return s.ljust(w)
    return s.rjust(w)


def punch_int(rng, n, w, left=False):
    s = str(n)
    if len(s) > w:
        raise ValueError(f"{n} does not fit I{w}")
    return s.ljust(w) if left and rng.random() < 0.3 else s.rjust(w)


def card_h(rng, p, title, qref, step, ibase):
    st = p["styles"]
    f_q = " " * 8 if qref is None else punch_real(rng, qref, 8, 2, st)
    f_s = " " * 6 if step is None else punch_real(rng, step, 6, 2, st)
    f_b = " " * 6 if ibase is None else punch_int(rng, ibase, 6, p["left_int"])
    return "H " + title.ljust(20)[:20] + f_q + f_s + f_b


def card_s(rng, p, cid, name, datum, scale, icls):
    st = p["styles"]
    f_d = " " * 7 if datum is None else punch_real(rng, datum, 7, 2, st)
    f_c = " " * 6 if scale is None else punch_real(rng, scale, 6, 3, st)
    f_k = " " * 3 if icls is None else punch_int(rng, icls, 3, p["left_int"])
    return "S " + cid + " " + name.ljust(12)[:12] + f_d + f_c + f_k


def card_t(rng, p, cid, stage, q):
    st = p["styles"]
    return "T " + cid + punch_real(rng, stage, 8, 2, st) + punch_real(rng, q, 8, 2, st)


def card_r(rng, p, cid, day, minute, stage, flag):
    return ("R " + cid + punch_int(rng, day, 3, p["left_int"]) + punch_int(rng, minute, 5, p["left_int"])
            + punch_real(rng, stage, 7, 2, p["styles"]) + " " + flag)


def new_id(rng, used, odd=False):
    while True:
        if odd and rng.random() < 0.4:
            cid = "".join(rng.choice(string.ascii_uppercase + string.ascii_lowercase + string.digits + "  -")
                          for _ in range(4))
        else:
            cid = "".join(rng.choice(string.ascii_uppercase) for _ in range(2)) + f"{rng.randrange(100):02d}"
        if cid not in used:
            used.add(cid)
            return cid


DEFAULTS = dict(
    styles=["pt"], left_int=False, nsta=(3, 6), npt=(4, 8), nrd=(12, 36),
    stage_grid=0.5, stage_top=(6.0, 14.0), q_top=(300.0, 4000.0), q_dec=2, read_dec=2,
    datum=(-2.0, 2.0), scale_choices=[1.0, 1.0, None, 0.305, 1.02], classes=[1, 2, 3],
    step_choices=[0.5, 1.0], ibase_choices=[0], flags=FLAGS_CLEAN, minute_grid=15, days=(1, 9),
    order="station", layout="classic", end_card=True, dup_stage=0.0, neg_q=False,
    empty_sta=0.0, twin_sta=0.0, redefine=0.0, orphans=0, extra_cards=0, late_tables=0.0,
    mid_header=0.0, trim=False, seqno=False, odd_ids=False, read_span=(-1.0, 2.5),
    header=True, big_time=False, nrd_choices=None, tiny_qref=0.0,
)


def build(rng, **overrides):
    """Build one deck (list of card strings) from a scenario description."""
    p = dict(DEFAULTS)
    p.update(overrides)
    used = set()
    nsta = rng.randint(*p["nsta"])
    grid = p["stage_grid"]
    stations = []
    for _ in range(nsta):
        cid = new_id(rng, used, p["odd_ids"])
        npt = rng.randint(*p["npt"])
        top = rng.uniform(*p["stage_top"])
        lo = rng.choice([0.0, 0.0, 0.5, 1.0]) if grid else round(rng.uniform(-1.0, 2.0), 2)
        stages = set()
        for _ in range(npt * 4):
            if len(stages) >= npt:
                break
            x = rng.uniform(lo, top)
            stages.add(round(round(x / grid) * grid, 2) if grid else round(x, 2))
        stages = sorted(stages)
        qtop = rng.uniform(*p["q_top"])
        qs = sorted(round(rng.uniform(0.0, qtop), p["q_dec"]) for _ in stages)
        if p["neg_q"]:
            off = round(rng.uniform(0.0, qtop * 0.4), p["q_dec"])
            qs = [max(-9999.0, round(q - off, 2)) for q in qs]
        table = list(zip(stages, qs))
        if table and rng.random() < p["dup_stage"]:
            s0, _ = rng.choice(table)
            table.append((s0, round(rng.uniform(0.0, qtop), 2)))
        rng.shuffle(table) if p["layout"] != "classic" else None
        stations.append(dict(
            cid=cid, name=rng.choice(NAMES), datum=round(rng.uniform(*p["datum"]), 2),
            scale=rng.choice(p["scale_choices"]), icls=rng.choice(p["classes"]), table=table,
            lo=stages[0] if stages else 0.0, hi=stages[-1] if stages else 1.0, qtop=qtop,
        ))

    # readings
    readings = []
    template = None
    for k, s in enumerate(stations):
        if rng.random() < p["empty_sta"]:
            continue
        if template is not None and rng.random() < p["twin_sta"]:
            # same table and same readings as an earlier station -> equal means
            src, src_reads = template
            s["table"], s["datum"], s["scale"] = list(src["table"]), src["datum"], src["scale"]
            s["lo"], s["hi"] = src["lo"], src["hi"]
            readings.extend((t, k, stg, fl) for (t, _, stg, fl) in src_reads)
            continue
        n = rng.choice(p["nrd_choices"]) if p["nrd_choices"] else rng.randint(*p["nrd"])
        t = rng.randrange(0, 1440 // p["minute_grid"]) * p["minute_grid"]
        own = []
        scale = s["scale"] or 1.0
        for _ in range(n):
            t += rng.randint(1, 12 if not p["big_time"] else 2000) * p["minute_grid"]
            target = rng.uniform(s["lo"] + p["read_span"][0], s["hi"] + p["read_span"][1])
            raw = target / scale - s["datum"]
            raw = max(-999.0, min(9999.0, raw))
            own.append((t, k, round(raw, p["read_dec"]), rng.choice(p["flags"])))
        readings.extend(own)
        if template is None or rng.random() < 0.3:
            template = (s, own)
    if p["order"] == "time":
        readings.sort(key=lambda r: (r[0], r[1]))
    elif p["order"] == "shuffle":
        rng.shuffle(readings)
    elif p["order"] == "swap":  # mostly ordered, a few neighbours exchanged
        for _ in range(max(1, len(readings) // 8)):
            i = rng.randrange(max(1, len(readings) - 1))
            if i + 1 < len(readings):
                readings[i], readings[i + 1] = readings[i + 1], readings[i]

    # control values
    span = max([s["hi"] - s["lo"] for s in stations] + [1.0])
    step = rng.choice(p["step_choices"])
    eff = 0.5 if (step is None or step < 0.05) else step
    if span / eff > 400:
        step = round(span / 200 + 0.01, 2)
    qmed = sorted(s["qtop"] for s in stations)[len(stations) // 2] if stations else 100.0
    qref = None if rng.random() < 0.08 else round(rng.uniform(0.15, 0.7) * qmed, 2)
    if rng.random() < p["tiny_qref"]:
        qref = round(rng.uniform(0.01, 0.09), 2)
    ibase = rng.choice(p["ibase_choices"])

    def rcard(r):
        t, k, stg, fl = r
        day, minute = t // 1440 + 1, t % 1440
        if p["big_time"] and rng.random() < 0.3 and t < 99999:
            day, minute = 1, t  # minutes past the first day are legal
        if day > 999:
            day, minute = 999, min(99999, t - 998 * 1440)
        return card_r(rng, p, stations[k]["cid"], day, minute, stg, fl)

    cards = []
    if p["header"]:
        cards.append(card_h(rng, p, rng.choice(TITLES), qref, step, ibase))
    if p["layout"] == "classic":
        for s in stations:
            cards.append(card_s(rng, p, s["cid"], s["name"], s["datum"], s["scale"], s["icls"]))
            for stg, q in s["table"]:
                cards.append(card_t(rng, p, s["cid"], stg, q))
        cards.extend(rcard(r) for r in readings)
    else:
        # stations first, then table and reading cards mixed
        body = []
        for s in stations:
            cards.append(card_s(rng, p, s["cid"], s["name"], s["datum"], s["scale"], s["icls"]))
            late = [pt for pt in s["table"] if rng.random() < p["late_tables"]]
            early = [pt for pt in s["table"] if pt not in late]
            for stg, q in early:
                cards.append(card_t(rng, p, s["cid"], stg, q))
            body.extend(("T", card_t(rng, p, s["cid"], stg, q)) for stg, q in late)
        rcards = [("R", rcard(r)) for r in readings]
        for item in body:
            rcards.insert(rng.randrange(len(rcards) + 1), item)
        cards.extend(c for _, c in rcards)

    def insert_random(card, lo=1):
        cards.insert(rng.randrange(min(lo, len(cards)), len(cards) + 1), card)

    for s in stations:
        if rng.random() < p["redefine"]:
            insert_random(card_s(rng, p, s["cid"], rng.choice(NAMES), round(rng.uniform(*p["datum"]), 2),
                                 rng.choice(p["scale_choices"]), rng.choice(p["classes"] + [0, 4, 7, -1])))
    for _ in range(p["orphans"]):
        cid = new_id(rng, used, p["odd_ids"])
        if rng.random() < 0.5:
            insert_random(card_t(rng, p, cid, round(rng.uniform(0, 9), 2), round(rng.uniform(0, 900), 2)))
        else:
            insert_random(card_r(rng, p, cid, rng.randint(1, 9), rng.randrange(1440),
                                 round(rng.uniform(0, 9), 2), rng.choice(p["flags"])))
    if rng.random() < p["mid_header"]:
        insert_random(card_h(rng, p, rng.choice(TITLES), round(rng.uniform(0.2, 0.9) * qmed, 2),
                             step, rng.choice(p["ibase_choices"])), lo=len(cards) // 3)
    for _ in range(p["extra_cards"]):
        kind = rng.choice(["blank", "comment", "unknown", "lower"])
        if kind == "blank":
            insert_random("")
        elif kind == "comment":
            insert_random("C " + rng.choice(["CHECKED BY J.R.", "REPUNCHED 11/86", "  ", "SEE FIELD BOOK 12"]))
        elif kind == "unknown":
            insert_random(rng.choice(["X", "*", "Z", "1", " R", " S"]) + " " + rng.choice(NAMES))
        else:
            insert_random(rng.choice(["r", "t", "s", "h", "e"]) + " AB12  1  100   2.50 G")
    if p["end_card"]:
        cards.append("E")
    if p["seqno"]:
        cards = [c.ljust(72) + f"{(i + 1) * 10:08d}" for i, c in enumerate(cards)]
        if rng.random() < 0.5:  # a note past column 80
            j = rng.randrange(len(cards))
            cards[j] = cards[j] + "  REPUNCHED"
    if p["trim"]:
        cards = [c.rstrip() for c in cards]
    else:
        cards = [c.ljust(80) if rng.random() < 0.5 else c for c in cards]
    return cards


ALL_STYLES = ["pt", "pt", "nopt", "nopt", "short", "lead", "left", "plus"]

CATEGORIES = {
    # ordinary production decks, like the samples shipped with the task
    "typical": dict(),
    # punching styles: implied decimal points, blank fields, left-justified numbers
    "punching": dict(styles=ALL_STYLES, left_int=True, scale_choices=[1.0, None, 0.305, 1.02, 2.5],
                     trim=True, stage_grid=0.25),
    # readings out of time order, a run base after the first reading
    "time-order": dict(order="shuffle", ibase_choices=[0, 720, 4321, 20000, -90], minute_grid=7,
                       nrd=(10, 30), days=(1, 20)),
    "time-swap": dict(order="swap", ibase_choices=[0, 45, 1500], minute_grid=5, nrd=(10, 30), neg_q=True),
    # stations visited rarely: hours to months between readings
    "long-record": dict(big_time=True, minute_grid=60, nrd=(15, 40), order="time"),
    # binary-exact data: stages in eighths, discharges in quarters
    "round-values": dict(stage_grid=0.125, q_dec=0, read_dec=1, scale_choices=[1.0, None, 0.5, 2.0],
                         datum=(0.0, 0.0), nrd_choices=[8, 8, 16, 40, 12, 20, 24, 32], nsta=(4, 8),
                         flags=["G"] * 8 + ["E"] * 2, step_choices=[0.25, 0.125, 0.5]),
    # more stations and table points than the program holds, redefinitions, orphans
    "limits": dict(nsta=(11, 16), npt=(1, 14), nrd=(3, 12), dup_stage=0.5, redefine=0.3, orphans=6,
                   odd_ids=True, empty_sta=0.2, layout="mixed", late_tables=0.3, classes=[0, 1, 2, 3, 4, 9],
                   tiny_qref=0.4),
    # stations with equal means: no readings at all, or identical records
    "ties": dict(nsta=(6, 12), nrd=(2, 8), empty_sta=0.4, twin_sta=0.5, order="time"),
    # floods: large discharges, long records, negative net flows
    "magnitude": dict(q_top=(20000.0, 99999.0), stage_top=(40.0, 900.0), stage_grid=0, big_time=True,
                      neg_q=True, nrd=(20, 60), read_span=(-5.0, 400.0), datum=(-50.0, 50.0),
                      scale_choices=[1.0, 3.281, 12.0], step_choices=[5.0, 12.5, 33.33]),
    # table cards after readings, second header, cards after E, no E, odd cards
    "card-order": dict(layout="mixed", late_tables=0.6, mid_header=0.7, extra_cards=8, order="time",
                       flags=FLAGS_ODD, redefine=0.4, seqno=True, classes=[1, 2, 3, 0, 5],
                       step_choices=[0.5, None, 0.04, 0.25]),
    # stages in tenths, rating check listing with steps that are not exact in binary
    "listing-step": dict(stage_grid=0.1, step_choices=[0.1, 0.1, 0.2, 0.05, 0.3, 0.15, 0.7, 0.6, 0.25, None, 0.04],
                         nsta=(2, 5), stage_top=(3.0, 25.0), nrd=(6, 20)),
}

HIDDEN_PLAN = [("typical", 6), ("punching", 8), ("time-order", 6), ("time-swap", 4), ("long-record", 6),
               ("round-values", 8),
               ("limits", 8), ("ties", 8), ("magnitude", 8), ("card-order", 8), ("listing-step", 8)]

SPECIAL = [
    ("empty-deck", []),
    ("end-card-only", ["E"]),
    ("blank-card-only", [""]),
    ("header-only", ["H LONELY HEADER       250.00  0.25    60"]),
    ("station-without-table", ["S AB12 MILL CREEK     0.00 1.000  1", "R AB12  1  100   2.50 G", "E"]),
    ("cards-after-end", ["S AB12 MILL CREEK     0.00 1.000  1", "T AB12    0.00    0.00",
                         "T AB12   10.00  500.00", "R AB12  1  100   2.50 G", "E",
                         "R AB12  1  200   9.50 G", "S ZZ99 NEVER SEEN     0.00 1.000  1"]),
]


def deck_bytes(cards):
    return ("".join(c + "\n" for c in cards)).encode("ascii")


def random_deck(rng, category, **extra):
    return build(rng, **dict(CATEGORIES[category], **extra))


# steps of the rating check listing used by the "listing-step" decks, in order
LISTING_STEPS = [0.1, 0.05, 0.2, 0.1, 0.3, 0.15, 0.08, 0.7]


def hidden_decks(seed=20261123):
    """The fixed evaluation suite: list of (name, category, deck bytes)."""
    decks = []
    for category, count in HIDDEN_PLAN:
        for i in range(count):
            rng = random.Random(f"{seed}/{category}/{i}")
            extra = {"step_choices": [LISTING_STEPS[i]]} if category == "listing-step" else {}
            cards = random_deck(rng, category, **extra)
            if category == "card-order" and i % 3 == 0 and cards and cards[-1][:1] == "E":
                cards.pop()  # deck without an E card
            if category == "card-order" and i % 3 == 1:
                j = len(cards) * 2 // 3  # E card before the end of the deck
                cards.insert(j, "E")
            decks.append((f"{category}-{i + 1}", category, deck_bytes(cards)))
    for name, cards in SPECIAL:
        decks.append((name, "special", deck_bytes(cards)))
    return decks


if __name__ == "__main__":
    import sys
    for name, category, data in hidden_decks():
        print(name, category, len(data.splitlines()))
    if len(sys.argv) > 1:
        sys.stdout.write(dict((n, d) for n, _, d in hidden_decks())[sys.argv[1]].decode())
