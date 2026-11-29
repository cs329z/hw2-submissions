"""Generate the LedgerPro 3 sample files (agent-visible) and hidden test files.

This is the *encoder* for format version 5 as described in tests/FORMAT.md. Expected
outputs are produced from the logical model here, independently of the
reference decoder in solution/parse_ledger.py; the two are cross-checked at the
end of the run.

Fairness: every format feature (see FEATURES) is asserted to occur in at least
two of the eight agent-visible samples, so everything the hidden files exercise
can be observed in data the agent has.

Usage:  python3 tests/generate.py        (from the task root; deterministic)
"""

import csv
import datetime as dt
import json
import random
import shutil
import struct
import sys
import zlib
from pathlib import Path

TASK = Path(__file__).resolve().parent.parent
SAMPLES = TASK / "environment" / "samples"
HIDDEN = TASK / "tests" / "hidden"
EXPECTED = TASK / "tests" / "expected.json"
SEED = 32927
EPOCH = dt.date(1900, 1, 1)
MEMO_LIMIT = 24          # bytes per inline memo chunk
BACKREF_WINDOW = 63      # entries the legacy encoder searches for a repeated memo
VERSION = 5              # written to header byte 4
XOR_STEP = 61
COLUMNS = ["entry_id", "date", "kind", "account", "counterparty", "currency", "amount", "memo"]

FEATURES = [
    "neg_date", "multi_byte_date", "id_gap", "varint3", "amount5", "no_cpty",
    "cur_override", "backref1", "backref_gt1", "backref_spans_reversal",
    "backref_spans_nonentry", "backref_to_continued", "empty_memo", "cont1",
    "cont_chain2", "reversal", "reversal_spans_id_gap", "reversal_of_override",
    "padding", "non_ascii", "small_amount", "front_shared", "date_escape",
]

CURRENCIES = {
    2: ["USD", "EUR", "GBP", "CAD", "AUD", "CHF"],
    0: ["JPY", "KRW", "ISK", "CLP"],
    3: ["KWD", "BHD", "OMR", "JOD"],
}
ACCOUNTS = ["Rent", "Payroll", "AWS", "Office Supplies", "Travel", "Legal Fees",
            "Insurance", "Utilities", "Marketing", "Software Licenses", "Consulting",
            "Bank Fees", "Sales Revenue", "Interest Income", "Equipment", "Meals",
            "Recruiting", "Taxes Payable", "Frais bancaires", "Dépenses diverses"]
COUNTERPARTIES = ["Acme Properties", "Société Générale", "Müller GmbH", "Amazon Web Services",
                  "Delta Air Lines", "Baker & McKenzie", "Østergaard ApS", "Zürich Versicherung",
                  "Pacific Gas & Electric", "Staples", "Nakamura Shōji", "García Consultores",
                  "First Republic", "Initech", "Globex Corp", "Umbrella LLC", "Café Lumière",
                  "Hooli", "Björk & Söner AB", "Wayne Enterprises"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
NAMES = ["Priya", "Tomás", "Chen", "Aoife", "Kwame", "Zoë", "Lars", "Ana"]
SHORT = ["Invoice {n}", "PO {n}", "Q{q} {acct}", "{mon} {acct}", "Refund – order {n}",
         "Reimb. {name}", "Wire ref {n}", "Façade repair", "Déjeuner client", "Card {n4}",
         "Adj {n}", "{mon} accrual"]
LONG = ["{acct} accrual true-up for {mon} {year}, per controller review",
        "Annual renewal: {cp} master services agreement #{n}",
        "Reclass from suspense – see ticket FIN-{n} (approved by {name})",
        "Quarterly true-up Q{q} {year}: {acct} vs. budget variance",
        "Prepaid {acct} amortisation, {mon}–{mon2} {year}, schedule {n}",
        "Duplicate payment recovered from {cp}; credit memo {n}"]


# ---------------------------------------------------------------- primitives
def uvarint(n):
    assert n >= 0
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def zz(n):
    return 2 * n if n >= 0 else -2 * n - 1


def fmt_amount(minor, scale):
    if scale == 0:
        return str(minor)
    sign = "-" if minor < 0 else ""
    q, r = divmod(abs(minor), 10 ** scale)
    return f"{sign}{q}.{r:0{scale}d}"


def split_memo(text):
    chunks, cur = [], ""
    for ch in text:
        if len((cur + ch).encode()) > MEMO_LIMIT:
            chunks.append(cur)
            cur = ch
        else:
            cur += ch
    chunks.append(cur)
    return chunks


# ---------------------------------------------------------------- content
def fill(rng, tmpl):
    return tmpl.format(n=rng.randint(1000, 99999), n4=rng.randint(1000, 9999), q=rng.randint(1, 4),
                       acct=rng.choice(ACCOUNTS), mon=rng.choice(MONTHS), mon2=rng.choice(MONTHS),
                       year=rng.randint(2016, 2025), name=rng.choice(NAMES), cp=rng.choice(COUNTERPARTIES))


def draw_amount(rng, scale):
    u = 10 ** scale
    r = rng.random()
    if r < 0.12:
        mag = rng.randint(1, u - 1) if u > 1 else rng.randint(1, 9)
    elif r < 0.82:
        mag = int(10 ** rng.uniform(0, 4.3) * u)
    elif r < 0.96:
        mag = int(10 ** rng.uniform(4.3, 7) * u)
    else:
        mag = rng.randint(2 ** 27 + 1, 2 ** 31)
    mag = max(1, mag)
    return -mag if rng.random() < 0.6 else mag


def draw_date_delta(rng):
    r = rng.random()
    if r < 0.70:
        return rng.randint(0, 3)
    if r < 0.85:
        return rng.randint(4, 30)
    if r < 0.95:
        return -rng.randint(1, 15)
    return rng.randint(64, 400)


def draw_id_delta(rng):
    r = rng.random()
    if r < 0.88:
        return 1
    if r < 0.98:
        return rng.randint(2, 9)
    return rng.randint(100, 5000)


# ---------------------------------------------------------------- one file
def build_file(rng, n_rows, scale, plain=False):
    cur = rng.choice(CURRENCIES[scale])
    alts = [c for c in CURRENCIES[scale] if c != cur]
    base_day = (dt.date(rng.randint(2015, 2025), rng.randint(1, 12), rng.randint(1, 28)) - EPOCH).days
    feats = set()
    logical = []            # ('pad',) | ('entry', dict) | ('cont', text) | ('rev', dict)
    rows, entries = [], []  # entries: dicts for ENTRY rows (memo, id, row, rec_pos, ...)
    day, last_id = base_day, 0

    def add_pads():
        k = rng.randint(1, 3)
        logical.extend([("pad",)] * k)
        feats.add("padding")

    def note_varints(*vals):
        for v in vals:
            if len(uvarint(v)) >= 3:
                feats.add("varint3")

    while len(rows) < n_rows:
        if not plain and rng.random() < 0.05:
            add_pads()
        candidates = [e for e in entries[-40:] if not e["reversed"]]
        if not plain and candidates and rng.random() < 0.08:
            # ------------------------------------------------ REVERSAL
            overrides = [e for e in candidates if e["cur_override"]]
            orig = rng.choice(overrides) if overrides and rng.random() < 0.5 else rng.choice(candidates)
            id_delta, dd = draw_id_delta(rng), draw_date_delta(rng)
            last_id += id_delta
            day += dd
            ref_back = last_id - orig["id"]
            row_dist = len(rows) - orig["row"]
            entry_dist = len(entries) - entries.index(orig)
            if ref_back != row_dist and ref_back != entry_dist:
                feats.add("reversal_spans_id_gap")
            if orig["cur_override"]:
                feats.add("reversal_of_override")
            if dd < 0:
                feats.add("neg_date")
            if zz(dd) >= 128:
                feats.add("multi_byte_date")
            if 15 <= zz(dd):
                feats.add("date_escape")
            if id_delta > 1:
                feats.add("id_gap")
            note_varints(id_delta, zz(dd), ref_back)
            feats.add("reversal")
            orig["reversed"] = True
            logical.append(("rev", {"id_delta": id_delta, "dd": dd, "ref_back": ref_back}))
            rows.append({"entry_id": str(last_id), "date": (EPOCH + dt.timedelta(days=day)).isoformat(),
                         "kind": "REVERSAL", "account": orig["account"], "counterparty": orig["counterparty"],
                         "currency": orig["currency"], "amount": fmt_amount(-orig["amount"], scale),
                         "memo": f"REVERSAL of #{orig['id']}"})
            continue
        # ---------------------------------------------------- ENTRY
        id_delta = rng.randint(1, 200000) if last_id == 0 else draw_id_delta(rng)
        dd = 0 if (last_id == 0 and rng.random() < 0.5) else draw_date_delta(rng)
        last_id += id_delta
        day += dd
        account = rng.choice(ACCOUNTS)
        cp = rng.choice(COUNTERPARTIES) if (plain or rng.random() < 0.75) else None
        cur_o = rng.choice(alts) if (not plain and rng.random() < 0.10) else None
        amount = draw_amount(rng, scale)
        r = rng.random()
        recent = [e for e in reversed(entries[-BACKREF_WINDOW:]) if e["memo"]]
        if plain:
            memo = fill(rng, rng.choice(SHORT)) + f" #{len(rows)}"
        elif r < 0.08:
            memo = ""
        elif r < 0.30 and recent:
            memo = rng.choice(recent[:12])["memo"]
        elif r < 0.44:
            memo = fill(rng, rng.choice(LONG))
        else:
            memo = fill(rng, rng.choice(SHORT))
        # encoding decision (deterministic legacy-encoder behaviour)
        memo_enc, conts = None, []
        if memo:
            for k, e in enumerate(reversed(entries[-BACKREF_WINDOW:]), start=1):
                if e["memo"] == memo:
                    memo_enc = ("back", k)
                    feats.add("backref1" if k == 1 else "backref_gt1")
                    between = logical[e["rec_pos"] + 1:]
                    if any(x[0] == "rev" for x in between):
                        feats.add("backref_spans_reversal")
                    if any(x[0] in ("pad", "cont") for x in between):
                        feats.add("backref_spans_nonentry")
                    if e["n_conts"]:
                        feats.add("backref_to_continued")
                    break
        if memo_enc is None:
            chunks = split_memo(memo)
            memo_enc, conts = ("inline", chunks[0]), chunks[1:]
            if not memo:
                feats.add("empty_memo")
            if len(conts) >= 1:
                feats.add("cont1")
            if len(conts) >= 2:
                feats.add("cont_chain2")
        if dd < 0:
            feats.add("neg_date")
        if zz(dd) >= 128:
            feats.add("multi_byte_date")
        if 15 <= zz(dd):
            feats.add("date_escape")
        if id_delta > 1 and last_id != id_delta:
            feats.add("id_gap")
        if cp is None:
            feats.add("no_cpty")
        if cur_o:
            feats.add("cur_override")
        if len(uvarint(zz(amount))) >= 5:
            feats.add("amount5")
        if scale > 0 and abs(amount) < 10 ** scale:
            feats.add("small_amount")
        if any(ord(c) > 127 for c in memo + account + (cp or "")):
            feats.add("non_ascii")
        note_varints(id_delta, zz(dd), zz(amount))
        e = {"id": last_id, "row": len(rows), "rec_pos": len(logical), "memo": memo, "account": account,
             "counterparty": cp or "", "currency": cur_o or cur, "amount": amount,
             "cur_override": bool(cur_o), "reversed": False, "n_conts": len(conts)}
        logical.append(("entry", {"id_delta": id_delta, "dd": dd, "account": account, "cp": cp,
                                  "cur": cur_o, "amount": amount, "memo": memo_enc}))
        for c in conts:
            logical.append(("cont", c))
        entries.append(e)
        rows.append({"entry_id": str(last_id), "date": (EPOCH + dt.timedelta(days=day)).isoformat(),
                     "kind": "ENTRY", "account": account, "counterparty": cp or "",
                     "currency": cur_o or cur, "amount": fmt_amount(amount, scale), "memo": memo})
    if not plain and rng.random() < 0.3:
        add_pads()

    # ---------------------------------------------------- serialise
    strings = []
    for item in logical:
        if item[0] == "entry":
            for s in (item[1]["account"], item[1]["cp"], item[1]["cur"]):
                if s is not None and s not in strings:
                    strings.append(s)
    strings.sort(key=lambda s: s.encode())
    idx = {s: i for i, s in enumerate(strings)}

    def head(kind, cp, cur, dz):
        return kind | (4 if cp else 0) | (8 if cur else 0) | (min(dz, 15) << 4)

    def esc(dz):
        return uvarint(dz) if dz >= 15 else b""

    def memo_field(enc):
        kind, v = enc
        if kind == "back":
            return uvarint(2 * v + 1)
        raw = v.encode()
        return uvarint(2 * len(raw)) + raw

    body = bytearray()
    for item in logical:
        if item[0] == "pad":
            body += b"\x00"
        elif item[0] == "cont":
            body += b"\x02" + memo_field(("inline", item[1]))
        elif item[0] == "rev":
            d = item[1]
            dz = zz(d["dd"])
            body += bytes([head(3, False, False, dz)]) + uvarint(d["id_delta"]) + esc(dz) + uvarint(d["ref_back"])
        else:
            d = item[1]
            dz = zz(d["dd"])
            body += bytes([head(1, d["cp"] is not None, d["cur"] is not None, dz)]) + uvarint(d["id_delta"]) + esc(dz)
            body += uvarint(idx[d["account"]])
            if d["cp"] is not None:
                body += uvarint(idx[d["cp"]])
            if d["cur"] is not None:
                body += uvarint(idx[d["cur"]])
            body += uvarint(zz(d["amount"])) + memo_field(d["memo"])
    strtab = bytearray(uvarint(len(strings)))
    prev = b""
    for s in strings:
        raw = s.encode()
        p = 0
        while p < min(len(raw), len(prev)) and raw[p] == prev[p]:
            p += 1
        if p:
            feats.add("front_shared")
        strtab += uvarint(p) + uvarint(len(raw) - p) + raw[p:]
        prev = raw
    key = rng.randint(1, 255)
    body = bytearray(b ^ ((key + XOR_STEP * j) & 0xFF) for j, b in enumerate(body))
    header = struct.pack("<4sBBI3sHIB", b"LP3\x1a", VERSION, scale, base_day, cur.encode(), len(logical),
                         20 + len(body), key)
    assert len(header) == 20
    data = header + bytes(body) + bytes(strtab)
    data += struct.pack("<I", zlib.crc32(data))
    return data, rows, feats


# ---------------------------------------------------------------- sets
def pick_samples(rng):
    scales = [2, 2, 2, 2, 0, 0, 3, 3]
    pool = {s: [build_file(rng, rng.randint(15, 60), s) for _ in range(80)] for s in set(scales)}
    chosen, counts = [], {f: 0 for f in FEATURES}
    for s in scales:
        # greedily pick the file that most reduces the remaining coverage deficit
        best = max(pool[s], key=lambda f: (sum(1 for x in f[2] if counts.get(x, 9) < 2), -len(f[1])))
        pool[s].remove(best)
        chosen.append(best)
        for x in best[2]:
            counts[x] = counts.get(x, 0) + 1
    return chosen, counts


def pick_hidden(rng):
    files = [build_file(rng, 1, 2, plain=True), build_file(rng, 60, 2, plain=True)]
    while len(files) < 30:
        s = rng.choices([2, 0, 3], weights=[6, 2, 2])[0]
        n = int(10 ** rng.uniform(0.7, 2.6))
        files.append(build_file(rng, n, s))
    counts = {f: sum(1 for x in files if f in x[2]) for f in FEATURES}
    return files, counts


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    rng = random.Random(SEED)
    for attempt in range(50):
        samples, sc = pick_samples(rng)
        if all(sc[f] >= 2 for f in FEATURES):
            break
    else:
        sys.exit(f"sample coverage not met: {sc}")
    for attempt in range(200):
        hidden, hc = pick_hidden(rng)
        if all(hc[f] >= 8 for f in FEATURES):
            break
    else:
        sys.exit(f"hidden coverage not met: {hc}")

    for d in (SAMPLES, HIDDEN):
        if d.exists():
            shutil.rmtree(d)
        d.mkdir(parents=True)
    for i, (data, rows, _) in enumerate(samples, start=1):
        (SAMPLES / f"s{i:02d}.dat").write_bytes(data)
        write_csv(SAMPLES / f"s{i:02d}.csv", rows)
    expected = {}
    for i, (data, rows, _) in enumerate(hidden, start=1):
        (HIDDEN / f"h{i:02d}.dat").write_bytes(data)
        expected[f"h{i:02d}"] = rows
    EXPECTED.write_text(json.dumps(expected, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    print("sample coverage (files):", sc)
    print("hidden coverage (files):", hc)
    print("hidden rows:", [len(r) for _, r, _ in hidden])

    # cross-check against the reference decoder
    sys.path.insert(0, str(TASK / "solution"))
    import parse_ledger  # noqa: E402
    bad = 0
    for i, (_, rows, _) in enumerate(samples, start=1):
        bad += parse_ledger.parse(str(SAMPLES / f"s{i:02d}.dat")) != rows
    for k, rows in expected.items():
        bad += parse_ledger.parse(str(HIDDEN / f"{k}.dat")) != rows
    print("reference decoder mismatches:", bad)
    if bad:
        sys.exit(1)


if __name__ == "__main__":
    main()
