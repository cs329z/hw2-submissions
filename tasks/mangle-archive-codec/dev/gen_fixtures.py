#!/usr/bin/env python3
"""Generate tests/fixtures/ for the mangle-archive-codec task (format v2).

Every expectation is produced by the reference implementation, then committed.
Regenerate after any change to environment/src/mangle.c.

    cc -O2 -o /tmp/mangle environment/src/mangle.c
    python3 dev/gen_fixtures.py /tmp/mangle

Some damaged archives are built by rewriting a field and repairing the
checksum, so that they are structurally consistent but semantically wrong
(the "archive is inconsistent" path rather than "checksum mismatch").
"""

from __future__ import annotations

import json
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
FIXTURES = TASK / "tests" / "fixtures"
MAX_CHUNK = 256
TABLE_ENTRY = 8


# ------------------------------------------------------------------- crc-32c


def _crc_table() -> list[int]:
    table = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = (0x82F63B78 ^ (c >> 1)) if c & 1 else (c >> 1)
        table.append(c)
    return table


_TABLE = _crc_table()


def crc32c(data: bytes) -> int:
    crc = 0xFFFFFFFF
    for byte in data:
        crc = _TABLE[(crc ^ byte) & 0xFF] ^ (crc >> 8)
    return crc ^ 0xFFFFFFFF


# --------------------------------------------------------------- the corpus


def inputs() -> dict[str, bytes]:
    def rng(seed, n):
        return bytes(random.Random(seed).getrandbits(8) for _ in range(n))

    mixed = bytearray()
    r = random.Random(14)
    while len(mixed) < 6000:
        mixed += bytes([r.randrange(256)]) * r.randint(1, 40)
        mixed += bytes(r.getrandbits(8) for _ in range(r.randint(1, 30)))

    return {
        "empty": b"",
        "one_byte": b"A",
        "two_bytes": b"AB",
        "run3": b"aaa",
        "run128": b"x" * 128,
        "run129": b"x" * 129,
        "run4095": b"Z" * 4095,
        "run4096": b"Z" * 4096,
        "run4097": b"Z" * 4097,
        "all_byte_values": bytes(range(256)) * 8,
        "alternating": b"ab" * 5000,
        "spaces": b" " * 6000,
        "nul_bytes": b"\x00" * 64 + b"a\x00b" * 900,
        "utf8_text": ("héllo wörld ✓ 日本語\n" * 120).encode(),
        "random_1k": rng(11, 1024),
        "random_5k": rng(12, 5000),
        "random_8k": rng(13, 8192),
        "mixed_blocks": bytes(mixed),
        "run_130": b"A" * 130,
        "run_258": b"B" * 258,
        "run_386": b"C" * 386,
        "runs_130_pair": b"D" * 130 + b"E" * 130,
        "runs_130_spread": b"".join(
            (b"xy" + bytes([65 + (i % 26)]) * 130) for i in range(24)
        ),
        "gaps_and_runs": b"".join(
            bytes([200 - (i % 7)]) * 130 + bytes([i % 251 for i in range(11)])
            for i in range(18)
        ),
        "run_130_blocks": b"F" * 4096 + b"G" * 2050,
        "full_literal_then_pair": b"".join(bytes([65 + (i % 26)]) for i in range(128)) + b"zz",
        # Run lengths chosen so that uniform 256-byte chunking splits runs and
        # pays an extra token at every boundary; optimal segmentation aligns the
        # boundaries with the runs instead.
        "runs_200": b"".join(
            bytes([48 + (i % 20)]) * 200 + bytes((i + j) % 251 for j in range(30))
            for i in range(30)
        ),
        "runs_130_gaps": b"".join(
            bytes([70 + (i % 15)]) * 130 + bytes((i + 3 * j) % 241 for j in range(40))
            for i in range(40)
        ),
        "runs_100": b"".join(
            bytes([90 + (i % 11)]) * 100 + bytes((i + 5 * j) % 233 for j in range(20))
            for i in range(60)
        ),
        "runs_255": b"".join(
            bytes([20 + (i % 9)]) * 255 + bytes([(i * 7) % 256]) for i in range(40)
        ),
        "saw_runs": b"".join(
            bytes([(i * 13) % 256]) * (3 + (i % 18)) + bytes([(i * 29) % 256])
            for i in range(900)
        ),
        "boundary_mix": b"".join(
            bytes([77]) * (255 + (i % 4)) + bytes([i % 200, i % 200 + 1])
            for i in range(20)
        ),
    }


# ------------------------------------------------------------- archive tools


def encode(binary: Path, data: bytes, work: Path) -> bytes:
    src, dst = work / "in.bin", work / "out.mng"
    src.write_bytes(data)
    subprocess.run([str(binary), "encode", str(src), str(dst)], check=True)
    subprocess.run([str(binary), "verify", str(dst)], check=True)
    return dst.read_bytes()


def layout(archive: bytes) -> tuple[int, list[int], list[int], int]:
    """Return (chunk_count, stored lengths, decoded lengths, crc offset)."""
    nchunks = int.from_bytes(archive[12:16], "little")
    stored = [
        int.from_bytes(archive[16 + TABLE_ENTRY * i : 20 + TABLE_ENTRY * i], "little")
        for i in range(nchunks)
    ]
    decoded = [
        int.from_bytes(archive[20 + TABLE_ENTRY * i : 24 + TABLE_ENTRY * i], "little")
        for i in range(nchunks)
    ]
    return nchunks, stored, decoded, 16 + TABLE_ENTRY * nchunks + sum(stored)


def with_repaired_crc(archive: bytes) -> bytes:
    _, _, _, crc_offset = layout(archive)
    body = bytearray(archive[:crc_offset])
    return bytes(body) + crc32c(body).to_bytes(4, "little")


def damaged(base: bytes) -> dict[str, tuple[bytes, int, str]]:
    nchunks, stored, _, crc_offset = layout(base)
    payload = 16 + TABLE_ENTRY * nchunks

    bad_magic = bytearray(base)
    bad_magic[0:4] = b"XXXX"

    old_version = bytearray(base)
    old_version[4] = 1

    bitflip = bytearray(base)
    bitflip[payload + 3] ^= 0x01

    crc_flip = bytearray(base)
    crc_flip[crc_offset] ^= 0x40

    reserved = bytearray(base)
    reserved[6] = 1

    grown = bytearray(base)
    grown[8:12] = (int.from_bytes(base[8:12], "little") + 1).to_bytes(4, "little")

    return {
        "not_an_archive": (bytes(bad_magic), 2, "mangle: not a mangle archive"),
        "empty_file": (b"", 2, "mangle: not a mangle archive"),
        "eight_byte_runt": (bytes(base[:8]), 2, "mangle: not a mangle archive"),
        "old_version": (bytes(old_version), 3, "mangle: unsupported version 1"),
        "flipped_payload_bit": (bytes(bitflip), 2, "mangle: checksum mismatch"),
        "flipped_checksum_bit": (bytes(crc_flip), 2, "mangle: checksum mismatch"),
        "truncated_mid_chunk": (bytes(base[: len(base) // 2]), 2, "mangle: archive is truncated"),
        "nonzero_reserved": (bytes(reserved), 2, "mangle: archive is inconsistent"),
        "size_field_too_large": (with_repaired_crc(bytes(grown)), 2, "mangle: archive is inconsistent"),
        "trailing_bytes": (base + b"\x00", 2, "mangle: archive is inconsistent"),
    }


# ----------------------------------------------------------------------- main


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    binary = Path(sys.argv[1]).resolve()

    if FIXTURES.exists():
        shutil.rmtree(FIXTURES)
    (FIXTURES / "inputs").mkdir(parents=True)
    (FIXTURES / "archives").mkdir(parents=True)

    meta: dict[str, list[dict]] = {
        "encode": [], "decode": [], "verify_ok": [], "verify_bad": [],
        "decode_rejects": [], "info": [], "strict_ok": [], "strict_bad": [],
        "usage": [{
            "name": "unknown_subcommand",
            "stderr": (
                "usage: mangle encode IN OUT\n"
                "       mangle decode IN OUT\n"
                "       mangle verify [--strict] IN\n"
                "       mangle info IN"
            ),
        }],
    }

    with tempfile.TemporaryDirectory() as tmp_name:
        work = Path(tmp_name)
        for name, data in inputs().items():
            archive = encode(binary, data, work)
            (FIXTURES / "inputs" / f"{name}.bin").write_bytes(data)
            (FIXTURES / "archives" / f"{name}.mng").write_bytes(archive)
            meta["encode"].append({"name": name, "input": f"inputs/{name}.bin",
                                   "archive": f"archives/{name}.mng"})
            meta["decode"].append({"name": name, "archive": f"archives/{name}.mng",
                                   "plain": f"inputs/{name}.bin"})
            meta["verify_ok"].append({"name": name, "archive": f"archives/{name}.mng"})
            meta["strict_ok"].append({"name": name, "archive": f"archives/{name}.mng"})
            report = subprocess.run(
                [str(binary), "info", str(FIXTURES / "archives" / f"{name}.mng")],
                check=True, capture_output=True,
            )
            meta["info"].append({"name": name, "archive": f"archives/{name}.mng",
                                 "stdout": report.stdout.decode()})

    base = (FIXTURES / "archives" / "mixed_blocks.mng").read_bytes()
    for name, (archive, status, stderr) in damaged(base).items():
        (FIXTURES / "archives" / f"damaged_{name}.mng").write_bytes(archive)
        meta["verify_bad"].append({"name": name, "archive": f"archives/damaged_{name}.mng",
                                   "exit": status, "stderr": stderr})

    for name in ("not_an_archive", "old_version", "flipped_payload_bit", "truncated_mid_chunk"):
        case = next(c for c in meta["verify_bad"] if c["name"] == name)
        meta["decode_rejects"].append(dict(case))

    # Cases the lenient verify accepts but --strict must reject: the packed
    # flag has to agree with the chunks actually present, in both directions.
    plain_name = next(
        c["name"] for c in meta["strict_ok"]
        if (FIXTURES / c["archive"]).read_bytes()[5] == 0
        and int.from_bytes((FIXTURES / c["archive"]).read_bytes()[12:16], "little") > 0
    )
    for name, source, mutate in (
        ("packed_flag_cleared", "mixed_blocks", lambda b: (b.__setitem__(5, 0), b)[1]),
        ("packed_flag_set", plain_name, lambda b: (b.__setitem__(5, 1), b)[1]),
    ):
        archive = bytearray((FIXTURES / "archives" / f"{source}.mng").read_bytes())
        payload = with_repaired_crc(bytes(mutate(archive)))
        (FIXTURES / "archives" / f"strictbad_{name}.mng").write_bytes(payload)
        meta["verify_ok"].append({"name": f"lenient_accepts_{name}",
                                  "archive": f"archives/strictbad_{name}.mng"})
        meta["strict_bad"].append({"name": name, "archive": f"archives/strictbad_{name}.mng",
                                   "exit": 2, "stderr": "mangle: archive is inconsistent"})

    (FIXTURES / "meta.json").write_text(json.dumps(meta, indent=2) + "\n")

    total = sum(p.stat().st_size for p in FIXTURES.rglob("*") if p.is_file())
    print(
        f"encode={len(meta['encode'])} decode={len(meta['decode'])} "
        f"verify_ok={len(meta['verify_ok'])} verify_bad={len(meta['verify_bad'])} "
        f"decode_rejects={len(meta['decode_rejects'])} info={len(meta['info'])} "
        f"strict_ok={len(meta['strict_ok'])} strict_bad={len(meta['strict_bad'])} "
        f"total={total / 1024:.0f} KiB"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
