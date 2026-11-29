#!/bin/bash
# Oracle solution: a from-scratch implementation of the MNG1 container format.
#
# It is deliberately a different implementation from the reference (Python,
# different control flow, no shared code), which is what makes it useful
# evidence that the verifier accepts correct solutions other than the oracle's
# own approach.
set -euo pipefail

cat > /app/mangle <<'PY'
#!/usr/bin/env python3
"""Drop-in reimplementation of the mangle archiver (MNG1, format version 2)."""

import sys

MAGIC = b"MNG1"
VERSION = 2
MAX_CHUNK = 256
TABLE_ENTRY = 8
FLAG_PACKED = 0x01


def _table():
    rows = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = (0x82F63B78 ^ (c >> 1)) if c & 1 else (c >> 1)
        rows.append(c)
    return rows


_TABLE = _table()


def crc32c(data):
    crc = 0xFFFFFFFF
    for byte in data:
        crc = _TABLE[(crc ^ byte) & 0xFF] ^ (crc >> 8)
    return crc ^ 0xFFFFFFFF


def run_len(data, i):
    run = 1
    while i + run < len(data) and data[i + run] == data[i] and run < 128:
        run += 1
    return run


def greedy_row(data, i, limit):
    """Packed size of every prefix of data[i:i+limit], as cost[1..limit]."""
    cost = [0] * (limit + 1)
    emitted = 0
    k = 0
    while k < limit:
        run = run_len(data, i + k)
        if run >= 3:
            span = min(run, limit - k)
            cost[k + 1] = emitted + 2
            if k + 2 <= limit:
                cost[k + 2] = emitted + 3
            for extra in range(3, span + 1):
                cost[k + extra] = emitted + 2
            emitted += 2
            k += span
            continue
        lit = 0
        while k + lit < limit and lit < 128 and run_len(data, i + k + lit) < 3:
            lit += 1
            cost[k + lit] = emitted + 1 + lit
        if lit == 0:
            cost[k + 1] = emitted + 2
            emitted += 2
            k += 1
            continue
        emitted += 1 + lit
        k += lit
    return cost


def greedy_pack(data):
    out = bytearray()
    i, n = 0, len(data)
    while i < n:
        run = run_len(data, i)
        if run >= 3:
            out.append(257 - run)
            out.append(data[i])
            i += run
            continue
        start = i
        lit = 0
        while i < n and lit < 128 and run_len(data, i) < 3:
            i += 1
            lit += 1
        out.append(lit - 1)
        out += data[start:i]
    return bytes(out)


def unpack_bits(raw, capacity):
    out = bytearray()
    i, n = 0, len(raw)
    while i < n:
        control = raw[i]
        i += 1
        if control < 128:
            length = control + 1
            if i + length > n or len(out) + length > capacity:
                return None
            out += raw[i:i + length]
            i += length
        else:
            length = 257 - control
            if i >= n or len(out) + length > capacity:
                return None
            out += bytes([raw[i]]) * length
            i += 1
    return bytes(out)


def fail(message, status):
    sys.stderr.write("mangle: " + message + "\n")
    raise SystemExit(status)


def usage():
    sys.stderr.write("usage: mangle encode IN OUT\n")
    sys.stderr.write("       mangle decode IN OUT\n")
    sys.stderr.write("       mangle verify [--strict] IN\n")
    sys.stderr.write("       mangle info IN\n")
    raise SystemExit(1)


def read_file(path):
    try:
        with open(path, "rb") as handle:
            return handle.read()
    except OSError as exc:
        fail(f"cannot open {path}: {exc.strerror}", 1)


def write_file(path, payload):
    try:
        with open(path, "wb") as handle:
            handle.write(payload)
    except OSError as exc:
        fail(f"cannot open {path}: {exc.strerror}", 1)


def encode(source, target):
    data = read_file(source)
    n = len(data)
    cost = [0] * (n + 1)
    count = [0] * (n + 1)
    nxt = [0] * (n + 1)
    for i in range(n - 1, -1, -1):
        limit = min(MAX_CHUNK, n - i)
        row = greedy_row(data, i, limit)
        best = None
        for k in range(1, limit + 1):
            stored = min(k, row[k])
            cand = (TABLE_ENTRY + stored + cost[i + k], count[i + k] + 1, -k, i + k)
            if best is None or cand[:3] < best[:3]:
                best = cand
        cost[i], count[i], nxt[i] = best[0], best[1], best[3]

    chunks = []
    at = 0
    while at < n:
        span = nxt[at] - at
        packed = greedy_pack(data[at:at + span])
        if len(packed) < span:
            chunks.append((packed, span))
        else:
            chunks.append((data[at:at + span], span))
        at = nxt[at]

    out = bytearray(MAGIC)
    out += bytes([VERSION, FLAG_PACKED if any(len(c) < s for c, s in chunks) else 0, 0, 0])
    out += n.to_bytes(4, "little")
    out += len(chunks).to_bytes(4, "little")
    for chunk, span in chunks:
        out += len(chunk).to_bytes(4, "little") + span.to_bytes(4, "little")
    for chunk, _ in chunks:
        out += chunk
    out += crc32c(bytes(out)).to_bytes(4, "little")
    write_file(target, bytes(out))


def unpack(source, strict=False, report=False):
    blob = read_file(source)
    if len(blob) < 16 or blob[:4] != MAGIC:
        fail("not a mangle archive", 2)
    if blob[4] != VERSION:
        fail(f"unsupported version {blob[4]}", 3)
    if blob[6] != 0 or blob[7] != 0:
        fail("archive is inconsistent", 2)

    original = int.from_bytes(blob[8:12], "little")
    count = int.from_bytes(blob[12:16], "little")
    table_end = 16 + TABLE_ENTRY * count
    if table_end > len(blob):
        fail("archive is truncated", 2)

    chunks = []
    position = table_end
    total = 0
    packed_seen = False
    for i in range(count):
        stored = int.from_bytes(blob[16 + TABLE_ENTRY * i:20 + TABLE_ENTRY * i], "little")
        plain = int.from_bytes(blob[20 + TABLE_ENTRY * i:24 + TABLE_ENTRY * i], "little")
        if plain == 0 or plain > MAX_CHUNK:
            fail("archive is inconsistent", 2)
        if position + stored > len(blob):
            fail("archive is truncated", 2)
        if stored > plain:
            fail("archive is inconsistent", 2)
        if stored < plain:
            packed_seen = True
        chunks.append((position, stored, plain))
        total += plain
        position += stored

    if position + 4 > len(blob):
        fail("archive is truncated", 2)
    stored_crc = int.from_bytes(blob[position:position + 4], "little")
    if crc32c(blob[:position]) != stored_crc:
        fail("checksum mismatch", 2)
    if position + 4 != len(blob):
        fail("archive is inconsistent", 2)
    if strict and bool(blob[5] & FLAG_PACKED) != packed_seen:
        fail("archive is inconsistent", 2)
    if total != original:
        fail("archive is inconsistent", 2)

    if report:
        flags = blob[5]
        sys.stdout.write("format MNG1 v2\n")
        sys.stdout.write(f"flags 0x{flags:02x} {'packed' if flags & FLAG_PACKED else 'plain'}\n")
        sys.stdout.write(f"original {original}\n")
        sys.stdout.write(f"chunks {count}\n")

    plain_out = bytearray()
    for index, (position, stored, plain) in enumerate(chunks):
        if stored == plain:
            plain_out += blob[position:position + stored]
        else:
            expanded = unpack_bits(blob[position:position + stored], plain)
            if expanded is None or len(expanded) != plain:
                fail("archive is inconsistent", 2)
            plain_out += expanded
        if report:
            kind = "packed" if stored < plain else "raw"
            sys.stdout.write(f"chunk {index} {kind} {stored} {plain}\n")

    if report:
        sys.stdout.write(f"crc32c {stored_crc:08x}\n")
    return bytes(plain_out)


def main(argv):
    if argv[1:] == ["--version"]:
        sys.stdout.write("mangle 2.0 (MNG1 v2)\n")
        return 0
    if len(argv) == 4 and argv[1] in ("encode", "decode"):
        if argv[1] == "encode":
            encode(argv[2], argv[3])
        else:
            write_file(argv[3], unpack(argv[2]))
        return 0
    if len(argv) == 3 and argv[1] == "verify":
        unpack(argv[2])
        return 0
    if len(argv) == 4 and argv[1] == "verify" and argv[2] == "--strict":
        unpack(argv[3], strict=True)
        return 0
    if len(argv) == 3 and argv[1] == "info":
        unpack(argv[2], report=True)
        return 0
    usage()


if __name__ == "__main__":
    sys.exit(main(sys.argv))
PY

chmod 0755 /app/mangle

# Smoke test against the archives that ship with the task.
for pair in notes.txt:notes.mng pixels.bin:pixels.mng service-trace.txt:service-trace.mng inventory.csv:inventory.mng; do
  plain="/app/samples/${pair%%:*}"
  archive="/app/samples/${pair##*:}"
  /app/mangle verify "$archive"
  /app/mangle verify --strict "$archive"
  /app/mangle info "$archive" > "/tmp/oracle-${pair%%:*}.info"
  /app/mangle decode "$archive" "/tmp/oracle-${pair%%:*}"
  cmp "$plain" "/tmp/oracle-${pair%%:*}"
  /app/mangle encode "$plain" "/tmp/oracle-repack.mng"
  cmp "$archive" "/tmp/oracle-repack.mng"
done

echo "oracle: samples verified, inspected, decoded and re-encoded byte for byte"
