"""Generator for the TXLG v3 legacy transaction-log format (ground truth lives here, never in the image).

Encoding summary (hidden from the agent; it must infer it from samples):
  header  "TXLG" u8 rev=3 u8 0 u16 nblocks u32 base_ts
  block   u8 type, u8 codec(0 raw, 1 zlib), u32 len, payload, u32 crc32(payload)
  type 1  string table, front-coded over its sorted strings: uvarint n, then n x (uvarint shared, uvarint len, suffix bytes).
          Strings are encoded in EBCDIC code page 037 (cp037). A later type-1 block APPENDS new strings (indices continue; front-coding restarts in each block).
  type 2  a chunk of ONE continuous record stream: chunk boundaries fall anywhere, even inside a record. Record byte0 = kind (low 3 bits) | presence flags (0x08 store, 0x10 item,
          0x20 currency; SALE only, absent => same as previous sale)
     1 SALE        zz dt, uvarint txid-delta (vs previous sale's txid, first vs 0), [uv store], [uv item], [u8 cur], uv amount
     2 VOID        zz dt, uv back           (back = 1 means the most recent sale so far)
     3 REFUND      zz dt, uv back, uv amount
     4 CORRECTION  zz dt, uv back, uv new_amount
     5 CLOCK       absolute time as MS-DOS/FAT packed date-time (u16 time, u16 date, little-endian; 2-s resolution, UTC);
                   resets the delta chain
     6 UNVOID      zz dt, uv back           (void reversal: the sale is reinstated)
"""
import csv
import datetime
import io
import random
import struct
import zlib

CURRENCIES = [("USD", 2), ("JPY", 0), ("BHD", 3), ("EUR", 2)]
STORES = ["Harbor St #12", "Harbor St #14", "Joe's Deli, Midtown", "Joe's Deli, Uptown", "Kiosk \"North\"",
          "Airport T2", "Airport T3", "Café Lumière", "Depot 7"]
ITEMS = ["espresso", "espresso double", "bagel, toasted", "bagel", "water 500ml", "water 1.5l", "gift card",
         "sandwich", "croissant", "tea (large)", "tea (small)", "headphones"]
NEW_STORES = ["Harbor St #16", "Pier 39 Kiosk"]
NEW_ITEMS = ["matcha latte", "espresso tonic"]
# only in freshly generated verification logs: names with characters that never occur in the samples.
# They use only characters whose encoding is identical in every Latin EBCDIC variant (cp037/cp500/cp1140/cp273/cp1026),
# so recognising "EBCDIC" is required (a table fitted to the samples fails) but the exact variant is not.
EXTRA_STORES = ["Zurich HB / Gate B", "Quay 9 + Lobby", "Vending West 4"]
EXTRA_ITEMS = ["yuzu & ginger", "quinoa bowl (vegan)", "Kvass 0,3l"]
HEADER = ["txid", "time", "store", "item", "currency", "amount", "refunded", "status"]


def uvarint(n):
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
    return uvarint((n << 1) if n >= 0 else ((-n << 1) - 1))


def fmt_amount(minor, scale):
    if scale == 0:
        return str(minor)
    s = str(minor).rjust(scale + 1, "0")
    return s[:-scale] + "." + s[-scale:]


def front_code(strings):
    out = bytearray(uvarint(len(strings)))
    prev = b""
    for s in strings:
        b = s.encode("cp037")
        k = 0
        while k < min(len(b), len(prev)) and b[k] == prev[k]:
            k += 1
        out += uvarint(k) + uvarint(len(b) - k) + b[k:]
        prev = b
    return bytes(out)


def dos_datetime(ts):
    t = datetime.datetime.fromtimestamp(ts, datetime.timezone.utc)
    time = (t.hour << 11) | (t.minute << 5) | (t.second // 2)
    date = ((t.year - 1980) << 9) | (t.month << 5) | t.day
    return struct.pack("<HH", time, date)


def make_log(seed, n_sales=None, extended=False, n_clocks=None):
    """n_clocks: exact number of CLOCK records (used for the samples); default is ~5% of sales."""
    """Return (binary_bytes, expected_rows)."""
    rng = random.Random(seed)
    n_sales = n_sales or rng.randint(60, 90)
    base_ts = rng.randint(1_600_000_000, 1_700_000_000)
    new_stores = NEW_STORES + (EXTRA_STORES if extended else [])
    new_items = NEW_ITEMS + (EXTRA_ITEMS if extended else [])
    strings = sorted(set(STORES + ITEMS), key=lambda x: x.encode("cp037"))
    strings2 = sorted(set(new_stores + new_items), key=lambda x: x.encode("cp037"))
    idx = {s: i for i, s in enumerate(strings + strings2)}
    switch = n_sales // 2  # sales from this index on may use the appended strings

    events = []  # [ts, kind, payload]
    sales = []
    txid = rng.randint(90_000, 2_000_000)
    t = base_ts + rng.randint(0, 3600)
    store, item, cur = rng.choice(STORES), rng.choice(ITEMS), rng.randrange(4)
    for n in range(n_sales):
        txid += rng.randint(1, 400)
        t += rng.randint(5, 900)
        stores = STORES + new_stores * 2 if n >= switch else STORES
        items = ITEMS + new_items * 2 if n >= switch else ITEMS
        if rng.random() < 0.55 or (n == switch):
            store = rng.choice(stores) if n != switch else rng.choice(new_stores)
        if rng.random() < 0.6:
            item = rng.choice(items)
        if rng.random() < 0.35:
            cur = rng.randrange(4)
        scale = CURRENCIES[cur][1]
        amount = rng.randint(1, 5000) * (10 ** scale) // rng.choice([1, 1, 10]) + rng.randint(0, 99)
        sale = dict(txid=txid, ts=t, store=store, item=item, cur=cur, orig=amount, amount=amount,
                    refunded=0, void=False)
        sales.append(sale)
        events.append([t, 1, sale])
    for s in sales:
        r = rng.random()
        if r < 0.12:
            s["void"] = True
            vt = s["ts"] + rng.randint(1, 600)
            events.append([vt, 2, s])
            if rng.random() < 0.3:  # rare: void reversal
                s["void"] = False
                events.append([vt + rng.randint(30, 3600), 6, s])
            continue
        if rng.random() < 0.07:  # rare: price correction
            new = max(1, s["orig"] + rng.choice([-1, 1]) * rng.randint(1, max(1, s["orig"] // 3)))
            if new != s["orig"]:
                s["amount"] = new
                events.append([s["ts"] + rng.randint(1, 900), 4, (s, new)])
        if r < 0.40:
            k = rng.choice([1, 1, 2])
            remaining = s["amount"]
            for j in range(k):
                if remaining <= 0:
                    break
                amt = remaining if (j == k - 1 and rng.random() < 0.5) else rng.randint(1, remaining)
                remaining -= amt
                s["refunded"] += amt
                events.append([s["ts"] + rng.randint(1, 7200) * (j + 1), 3, (s, amt)])
    events.sort(key=lambda e: e[0] + (rng.randint(-1800, 1800) if e[1] != 1 else 0))

    def target(e):
        return e[2] if e[1] in (1, 2, 6) else e[2][0]

    order, seen, pending = [], set(), []
    for e in events:
        tg = target(e)
        if e[1] == 1:
            order.append(e)
            seen.add(tg["txid"])
            still = []
            for p in pending:
                (order.append(p) if target(p)["txid"] in seen else still.append(p))
            pending = still
        elif tg["txid"] in seen:
            order.append(e)
        else:
            pending.append(e)
    order.extend(pending)
    # a void reversal must follow its void in log order
    pos = {}
    fixed = []
    for e in order:
        if e[1] == 6:
            continue  # emitted right after its void below
        fixed.append(e)
        if e[1] == 2:
            pos[("v", e[2]["txid"])] = True
            fixed.extend(x for x in order if x[1] == 6 and x[2]["txid"] == e[2]["txid"])
    order = fixed

    # rare: clock resync records (absolute timestamp) before some sales
    final = []
    sale_slots = [k for k, e in enumerate(order) if e[1] == 1 and k > 0]
    forced = set(rng.sample(sale_slots, n_clocks)) if n_clocks is not None else None
    for k, e in enumerate(order):
        if e[1] == 1 and final and (k in forced if forced is not None else rng.random() < 0.05):
            c = max(base_ts, e[0] - rng.randint(0, 120))
            final.append([c - (c % 2), 5, None])  # DOS time has 2-second resolution
        final.append(e)

    recs, sale_pos = [], {}
    prev_ts, prev_tx = base_ts, 0
    last = (None, None, None)
    n_seen = 0
    for ts, kind, data in final:
        if kind == 5:
            recs.append(bytes([5]) + dos_datetime(ts))
            prev_ts = ts
            continue
        dt = ts - prev_ts
        prev_ts = ts
        if kind == 1:
            s = data
            flags, body = 0, b""
            if s["store"] != last[0]:
                flags |= 0x08
                body += uvarint(idx[s["store"]])
            if s["item"] != last[1]:
                flags |= 0x10
                body += uvarint(idx[s["item"]])
            if s["cur"] != last[2]:
                flags |= 0x20
                body += bytes([s["cur"]])
            last = (s["store"], s["item"], s["cur"])
            recs.append(bytes([1 | flags]) + zz(dt) + uvarint(s["txid"] - prev_tx) + body + uvarint(s["orig"]))
            prev_tx = s["txid"]
            if n_seen == switch:
                split_at = len(recs) - 1
            n_seen += 1
            sale_pos[s["txid"]] = n_seen
        else:
            s = data if kind in (2, 6) else data[0]
            back = n_seen - sale_pos[s["txid"]] + 1
            rec = bytes([kind]) + zz(dt) + uvarint(back)
            if kind in (3, 4):
                rec += uvarint(data[1])
            recs.append(rec)

    blocks = [(1, front_code(strings))]
    seg1, seg2 = b"".join(recs[:split_at]), b"".join(recs[split_at:])
    for seg, extra in ((seg1, [(1, front_code(strings2))]), (seg2, [])):
        i = 0
        while i < len(seg):
            n = rng.randint(40, 160)  # chunk size in bytes: boundaries fall inside records
            blocks.append((2, seg[i:i + n]))
            i += n
        blocks.extend(extra)
    out = bytearray(b"TXLG" + struct.pack("<BBHI", 3, 0, len(blocks), base_ts))
    for btype, payload in blocks:
        codec = 1 if (btype == 2 and rng.random() < 0.5) else 0
        stored = zlib.compress(payload, 9) if codec else payload
        out += struct.pack("<BBI", btype, codec, len(stored)) + stored + struct.pack("<I", zlib.crc32(stored))

    rows = []
    for s in sales:
        code, scale = CURRENCIES[s["cur"]]
        if s["void"]:
            status = "VOID"
        elif s["refunded"] == 0:
            status = "OK"
        elif s["refunded"] == s["amount"]:
            status = "REFUNDED"
        else:
            status = "PARTIAL"
        time = datetime.datetime.fromtimestamp(s["ts"], datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        rows.append([str(s["txid"]), time, s["store"], s["item"], code, fmt_amount(s["amount"], scale),
                     fmt_amount(s["refunded"], scale), status])
    return bytes(out), rows


def rows_to_csv(rows):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(HEADER)
    w.writerows(rows)
    return buf.getvalue()
