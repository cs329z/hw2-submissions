#!/usr/bin/env python3
"""Reference TXLG v3 -> CSV converter (oracle). Usage: convert.py INPUT.txl OUTPUT.csv"""
import csv
import datetime
import struct
import sys
import zlib

TABLE = {247: '7', 164: 'u', 75: '.', 228: 'U', 210: 'K', 227: 'T', 242: '2', 148: 'm', 129: 'a', 137: 'i', 107: ',', 153: 'r', 193: 'A', 127: '"', 166: 'w', 130: 'b', 196: 'D', 244: '4', 149: 'n', 211: 'L', 249: '9', 215: 'P', 162: 's', 64: ' ', 131: 'c', 133: 'e', 123: '#', 125: "'", 213: 'N', 132: 'd', 134: 'f', 151: 'p', 243: '3', 136: 'h', 150: 'o', 245: '5', 209: 'J', 81: 'é', 84: 'è', 77: '(', 241: '1', 195: 'C', 146: 'k', 246: '6', 240: '0', 226: 'S', 93: ')', 147: 'l', 212: 'M', 135: 'g', 163: 't', 200: 'H'}
CUR = {0: ("USD", 2), 1: ("JPY", 0), 2: ("BHD", 3), 3: ("EUR", 2)}


class Reader:
    def __init__(self, b):
        self.b, self.i = b, 0

    def u8(self):
        v = self.b[self.i]
        self.i += 1
        return v

    def u32(self):
        (v,) = struct.unpack_from("<I", self.b, self.i)
        self.i += 4
        return v

    def uvarint(self):
        n = shift = 0
        while True:
            c = self.u8()
            n |= (c & 0x7F) << shift
            shift += 7
            if not c & 0x80:
                return n

    def zigzag(self):
        n = self.uvarint()
        return (n >> 1) ^ -(n & 1)


def fmt(minor, scale):
    if scale == 0:
        return str(minor)
    s = str(minor).rjust(scale + 1, "0")
    return s[:-scale] + "." + s[-scale:]


def convert(data):
    if data[:4] != b"TXLG":
        raise ValueError("bad magic")
    _ver, _flags, nblocks, ts = struct.unpack_from("<BBHI", data, 4)
    pos, strings, stream = 12, [], bytearray()
    for _ in range(nblocks):
        btype, codec, ln = struct.unpack_from("<BBI", data, pos)
        pos += 6
        stored = data[pos:pos + ln]
        pos += ln
        (crc,) = struct.unpack_from("<I", data, pos)
        pos += 4
        if zlib.crc32(stored) != crc:
            raise ValueError("CRC mismatch")
        payload = zlib.decompress(stored) if codec == 1 else stored
        if btype == 1:  # front-coded string table; later tables append (indices continue)
            r, prev = Reader(payload), b""
            for _ in range(r.uvarint()):
                shared, ln2 = r.uvarint(), r.uvarint()
                cur = prev[:shared] + r.b[r.i:r.i + ln2]
                r.i += ln2
                strings.append("".join(TABLE.get(x, "?") for x in cur))
                prev = cur
        elif btype == 2:  # chunks of one continuous record stream
            stream += payload
    sales, prev_tx, last = [], 0, [None, None, None]
    r = Reader(bytes(stream))
    while r.i < len(r.b):
        head = r.u8()
        kind = head & 0x07
        if kind == 5:  # clock resync: MS-DOS/FAT packed time + date (UTC)
            tm, dt_ = struct.unpack_from("<HH", r.b, r.i)
            r.i += 4
            ts = int(datetime.datetime(1980 + (dt_ >> 9), (dt_ >> 5) & 0xF, dt_ & 0x1F, tm >> 11, (tm >> 5) & 0x3F,
                                       (tm & 0x1F) * 2, tzinfo=datetime.timezone.utc).timestamp())
            continue
        ts += r.zigzag()
        if kind == 1:
            prev_tx += r.uvarint()
            if head & 0x08:
                last[0] = r.uvarint()
            if head & 0x10:
                last[1] = r.uvarint()
            if head & 0x20:
                last[2] = r.u8()
            sales.append(dict(tx=prev_tx, ts=ts, st=last[0], it=last[1], cu=last[2], am=r.uvarint(),
                              ref=0, void=False))
            continue
        s = sales[len(sales) - r.uvarint()]  # back-reference: 1 = most recent sale
        if kind == 2:
            s["void"] = True
        elif kind == 6:
            s["void"] = False  # void reversal
        elif kind == 3:
            s["ref"] += r.uvarint()
        elif kind == 4:
            s["am"] = r.uvarint()
        else:
            raise ValueError(f"unknown record kind {kind}")
    rows = []
    for s in sales:
        code, sc = CUR[s["cu"]]
        if s["void"]:
            status = "VOID"
        elif s["ref"] == 0:
            status = "OK"
        elif s["ref"] == s["am"]:
            status = "REFUNDED"
        else:
            status = "PARTIAL"
        t = datetime.datetime.fromtimestamp(s["ts"], datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        rows.append([s["tx"], t, strings[s["st"]], strings[s["it"]], code, fmt(s["am"], sc), fmt(s["ref"], sc), status])
    return rows


def main(src, dst):
    with open(src, "rb") as f:
        rows = convert(f.read())
    with open(dst, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["txid", "time", "store", "item", "currency", "amount", "refunded", "status"])
        w.writerows(rows)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
