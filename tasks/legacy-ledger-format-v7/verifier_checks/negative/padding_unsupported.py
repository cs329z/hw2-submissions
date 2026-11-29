"""Reference decoder for LedgerPro 3 .dat exports, format version 5 (see tests/FORMAT.md).

Version 5: bit-packed record head bytes, a sorted front-coded string table, and
the record region XOR-scrambled with a linear keystream keyed by header byte 19.
"""

import datetime as dt
import struct

EPOCH = dt.date(1900, 1, 1)
XOR_STEP = 61


class _Reader:
    def __init__(self, data, pos=0):
        self.data, self.pos = data, pos

    def u8(self):
        b = self.data[self.pos]
        self.pos += 1
        return b

    def uvarint(self):
        shift = value = 0
        while True:
            b = self.u8()
            value |= (b & 0x7F) << shift
            shift += 7
            if not b & 0x80:
                return value

    def raw(self, n):
        out = self.data[self.pos:self.pos + n]
        self.pos += n
        return out


def _unzz(z):
    return (z >> 1) if not z & 1 else -(z >> 1) - 1


def _amount(minor, scale):
    if scale == 0:
        return str(minor)
    sign = "-" if minor < 0 else ""
    q, r = divmod(abs(minor), 10 ** scale)
    return f"{sign}{q}.{r:0{scale}d}"


def parse(path):
    data = open(path, "rb").read()
    magic, ver, scale, base_day, cur, n_records, strtab_off, key = struct.unpack_from("<4sBBI3sHIB", data, 0)
    if magic != b"LP3\x1a" or ver != 5:
        raise ValueError("not a LedgerPro 3 version-5 file")
    default_cur = cur.decode("ascii")
    body = bytes(b ^ ((key + XOR_STEP * j) & 0xFF) for j, b in enumerate(data[20:strtab_off]))
    data = data[:20] + body + data[strtab_off:]

    st = _Reader(data, strtab_off)
    strings, prev = [], b""
    for _ in range(st.uvarint()):
        shared = st.uvarint()
        prev = prev[:shared] + st.raw(st.uvarint())
        strings.append(prev.decode("utf-8"))

    r = _Reader(data, 20)
    rows, entries, by_id = [], [], {}
    day, last_id = base_day, 0
    for _ in range(n_records):
        b0 = r.u8()
        tag, has_cp, has_cur, dz = b0 & 3, b0 & 4, b0 & 8, b0 >> 4
        if tag == 0x00:
            raise ValueError('unknown tag 0')
        if tag == 0x02:
            text = r.raw(r.uvarint() >> 1).decode("utf-8")
            rows[-1]["memo"] += text
            continue
        last_id += r.uvarint()
        if dz == 15:
            dz = r.uvarint()
        day += _unzz(dz)
        date = (EPOCH + dt.timedelta(days=day)).isoformat()
        if tag == 0x03:
            orig = by_id[last_id - r.uvarint()]
            rows.append({"entry_id": str(last_id), "date": date, "kind": "REVERSAL",
                         "account": orig["account"], "counterparty": orig["counterparty"],
                         "currency": orig["currency"], "amount": _amount(-orig["_minor"], scale),
                         "memo": f"REVERSAL of #{orig['entry_id']}"})
            continue
        account = strings[r.uvarint()]
        cp = strings[r.uvarint()] if has_cp else ""
        currency = strings[r.uvarint()] if has_cur else default_cur
        minor = _unzz(r.uvarint())
        m = r.uvarint()
        memo = entries[-(m >> 1)]["memo"] if m & 1 else r.raw(m >> 1).decode("utf-8")
        row = {"entry_id": str(last_id), "date": date, "kind": "ENTRY", "account": account,
               "counterparty": cp, "currency": currency, "amount": _amount(minor, scale),
               "memo": memo, "_minor": minor}
        rows.append(row)
        entries.append(row)
        by_id[last_id] = row
    return [{k: v for k, v in row.items() if not k.startswith("_")} for row in rows]
