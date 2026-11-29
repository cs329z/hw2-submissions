"""Independent LedgerPro .dat decoder (format version 5), written from FORMAT.md only."""
import datetime
import struct

FIELDS = ["entry_id", "date", "kind", "account", "counterparty",
          "currency", "amount", "memo"]
EPOCH = datetime.date(1900, 1, 1)


class _Reader:
    def __init__(self, data, pos=0):
        self.d = data
        self.p = pos

    def u8(self):
        b = self.d[self.p]
        self.p += 1
        return b

    def varint(self):
        result = shift = 0
        while True:
            b = self.u8()
            result |= (b & 0x7F) << shift
            shift += 7
            if not b & 0x80:
                return result

    def zz(self):
        z = self.varint()
        return z >> 1 if z % 2 == 0 else -(z >> 1) - 1

    def raw(self, n):
        out = self.d[self.p:self.p + n]
        if len(out) != n:
            raise ValueError("truncated")
        self.p += n
        return out


def _fmt_amount(units, scale):
    neg = units < 0
    a = -units if neg else units
    if scale == 0:
        s = str(a)
    else:
        q, r = divmod(a, 10 ** scale)
        s = "%d.%0*d" % (q, scale, r)
    return ("-" + s) if neg else s


def parse(path):
    with open(path, "rb") as f:
        data = f.read()
    if data[:4] != b"LP3\x1a":
        raise ValueError("bad magic")
    version = data[4]
    if version != 5:
        raise ValueError("unsupported version %d" % version)
    scale = data[5]
    base_day, = struct.unpack_from("<I", data, 6)
    default_ccy = data[10:13].decode("ascii")
    n_records, = struct.unpack_from("<H", data, 13)
    strtab_off, = struct.unpack_from("<I", data, 15)

    st = _Reader(data, strtab_off)
    n_str = st.varint()
    strings = []
    prev = b""
    for _ in range(n_str):
        shared = st.varint()
        if shared > len(prev):
            raise ValueError("bad front-coding")
        cur = prev[:shared] + st.raw(st.varint())
        strings.append(cur.decode("utf-8"))
        prev = cur

    key = data[19]
    region = bytes(b ^ ((key + 61 * j) & 0xFF)
                   for j, b in enumerate(data[20:strtab_off]))
    data = data[:20] + region + data[strtab_off:]

    r = _Reader(data, 20)

    def unzz(z):
        return z >> 1 if z % 2 == 0 else -(z >> 1) - 1
    cur_id = 0
    day = base_day
    rows = []            # output rows (dicts) in file order
    entry_memos = []     # memo bytes for each ENTRY record, in order (mutable)
    entries_by_id = {}   # entry_id -> (row dict, raw amount units)
    last_entry_row = None
    last_entry_idx = None

    def memo_field(n_entries_before):
        m = r.varint()
        if m % 2 == 0:
            return r.raw(m >> 1)
        k = m >> 1
        return entry_memos[n_entries_before - k]

    for _ in range(n_records):
        head = r.u8()
        tag = head & 0x03
        dz = head >> 4
        if tag in (0x00, 0x02) and head & 0xFC:
            raise ValueError("bad head byte 0x%02x at %d" % (head, r.p - 1))

        def id_and_date():
            # returns (id_delta, date_delta)
            idd = r.varint()
            z = r.varint() if dz == 15 else dz
            return idd, unzz(z)

        if tag == 0x00:
            continue
        if tag == 0x01:
            flags = (head >> 2) & 0x03
            idd, ddel = id_and_date()
            cur_id += idd
            day += ddel
            account = strings[r.varint()]
            cp = strings[r.varint()] if flags & 1 else ""
            ccy = strings[r.varint()] if flags & 2 else default_ccy
            units = r.zz()
            memo = memo_field(len(entry_memos))
            entry_memos.append(memo)
            row = {
                "entry_id": str(cur_id),
                "date": (EPOCH + datetime.timedelta(days=day)).isoformat(),
                "kind": "ENTRY",
                "account": account,
                "counterparty": cp,
                "currency": ccy,
                "amount": _fmt_amount(units, scale),
                "memo": None,  # filled at end from entry_memos
            }
            rows.append(row)
            last_entry_row = row
            last_entry_idx = len(entry_memos) - 1
            row["_idx"] = last_entry_idx
            entries_by_id[cur_id] = (row, units)
        elif tag == 0x02:
            m = r.varint()
            if m % 2:
                raise ValueError("continuation memo must be inline")
            chunk = r.raw(m >> 1)
            if last_entry_idx is None:
                raise ValueError("continuation without entry")
            entry_memos[last_entry_idx] += chunk
        elif tag == 0x03:
            # bits 2-3 are "ENTRY only"; the spec does not say they are clear here.
            idd, ddel = id_and_date()
            cur_id += idd
            day += ddel
            ref = cur_id - r.varint()
            orig, units = entries_by_id[ref]
            rows.append({
                "entry_id": str(cur_id),
                "date": (EPOCH + datetime.timedelta(days=day)).isoformat(),
                "kind": "REVERSAL",
                "account": orig["account"],
                "counterparty": orig["counterparty"],
                "currency": orig["currency"],
                "amount": _fmt_amount(-units, scale),
                "memo": "REVERSAL of #%d" % ref,
            })
        else:
            raise ValueError("unknown tag 0x%02x at %d" % (tag, r.p - 1))

    if r.p != strtab_off:
        raise ValueError("record region ended at %d, strtab_off %d"
                         % (r.p, strtab_off))

    out = []
    for row in rows:
        if row["kind"] == "ENTRY":
            row["memo"] = entry_memos[row.pop("_idx")].decode("utf-8")
        out.append({k: row[k] for k in FIELDS})
    return out
