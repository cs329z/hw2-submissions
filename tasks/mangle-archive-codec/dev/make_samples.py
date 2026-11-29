#!/usr/bin/env python3
"""Regenerate the three sample pairs shipped in environment/samples/.

The samples are committed to the repo; this script exists so they can be
reproduced exactly. Run it after any change to mangle.c, and record the
resulting archives in the same commit as the fixture update.

    python3 dev/make_samples.py ./mangle

Requires the reference binary (see environment/src/mangle.c).

Sample design -- each one exposes a different part of the format:

  notes.txt   highly compressible text, 2 blocks: reveals the block
              compression scheme and the "packed only when smaller" rule.
  pixels.bin  incompressible binary, 1 block: reveals the verbatim block
              path, the header, the chunk table and the trailer.
  service-trace.txt  ~3 blocks of mixed content: reveals the 4096-byte block split,
              the inter-chunk alignment padding, and both block kinds
              side by side in one archive.
  inventory.csv  exactly two full blocks: reveals that the block size is a
              fixed 4096 and that a full final block is not padded or merged.
"""

from __future__ import annotations

import random
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SAMPLES = HERE.parent / "environment" / "samples"


def notes() -> bytes:
    header = "Meeting notes -- storage working group\n" "22 November 2026, room 4B\n\n"
    rule = "+" + "-" * 38 + "+" + "-" * 18 + "+" + "-" * 12 + "+\n"
    cols = [
        ("format version", "1", "frozen"),
        ("block size", "4096 bytes", "fixed"),
        ("block scheme", "verbatim or packed", "per block"),
        ("archive trailer", "integrity value", "4 bytes"),
        ("alignment", "16 bytes", "every block"),
        ("timestamps", "not stored", "by design"),
        ("owner / mode", "not stored", "by design"),
        ("reproducible", "yes", "required"),
    ]
    body = [rule]
    for name, value, note in cols:
        body.append(f"| {name:<36} | {value:<16} | {note:<10} |\n")
    body.append(rule)
    table = "".join(body)

    prose = (
        "Decisions\n"
        "    keep the container format frozen at version 1 for the next year\n"
        "    the archiver must stay byte-for-byte reproducible on any machine\n"
        "    no timestamps inside the archive, ever\n"
        "\n"
        "Open questions\n"
        "    do we need a second integrity value for the header alone?\n"
        "    can the block scheme be replaced without a version bump?  Probably not.\n"
        "\n"
    )
    return (header + table + prose * 3 + table * 2).encode()


def pixels() -> bytes:
    rng = random.Random(20261122)
    return bytes(rng.getrandbits(8) for _ in range(900))


def inventory() -> bytes:
    rng = random.Random(4096)
    rows = ["sku,qty,unit_price,warehouse"]
    while len("\n".join(rows)) < 8192:
        rows.append(
            f"SKU-{rng.getrandbits(20):05d},{rng.randrange(99)},"
            f"{rng.randrange(10000) / 100:.2f},WH-{rng.randrange(8)}"
        )
    body = ("\n".join(rows) + "\n").encode()
    return body[:8192]


def server_log() -> bytes:
    rng = random.Random(329)
    out = []
    for i in range(150):
        level = "INFO" if rng.random() < 0.8 else "WARN"
        out.append(
            f"2026-11-22T{rng.randrange(24):02d}:{rng.randrange(60):02d}:"
            f"{rng.randrange(60):02d}Z {level} worker={rng.randrange(4)} "
            f"req={rng.getrandbits(32):08x} latency_ms={rng.randrange(400)}"
        )
        if i % 17 == 0:
            out.append("---- connection reset by peer, retrying ----")
    out.append("A" * 3000)
    out.append("".join(chr(32 + (i % 90)) for i in range(1500)))
    return ("\n".join(out) + "\n").encode()


CASES = {
    "notes.txt": notes,
    "pixels.bin": pixels,
    "service-trace.txt": server_log,
    "inventory.csv": inventory,
}


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    binary = Path(sys.argv[1]).resolve()
    SAMPLES.mkdir(parents=True, exist_ok=True)

    for name, build in CASES.items():
        data = build()
        plain = SAMPLES / name
        archive = SAMPLES / (plain.stem + ".mng")
        plain.write_bytes(data)
        subprocess.run([str(binary), "encode", str(plain), str(archive)], check=True)
        check = subprocess.run([str(binary), "verify", str(archive)])
        if check.returncode != 0:
            print(f"verify failed for {archive}", file=sys.stderr)
            return 1
        print(
            f"{name:12s} {len(data):6d} B -> {archive.name:16s} "
            f"{archive.stat().st_size:6d} B"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
