"""Power-loss-safe key-value store on raw NOR flash (oracle solution).

Design
------
* Sector header (first 32 bytes): magic, sector_seq, erase_count, CRC. A sector is part of
  the log iff its header is valid, and a sector is always erased *before* its header is
  programmed, so a half-erased sector never looks valid.
* Records are written with one program() call each: magic, flags, payload length,
  txn_seq, payload, CRC. A record's payload holds whole put/delete ops only. A transaction
  can be larger than a sector (up to ~7,000 bytes), so it may take several records across
  several sectors. Its final record carries the LAST flag.
* Recovery replays valid sectors in sector_seq order and buffers the ops of the current
  txn_seq. They are applied only when the LAST record is read. A record with a different
  txn_seq discards any unfinished transaction, and txn_seq always increases past every seq
  ever seen, so leftovers of an interrupted commit can never merge into a new one. A record
  that fails its CRC, or non-0xFF bytes where free space should be, ends that sector
  ("sealed"): it is never programmed again, so new data is never ANDed onto a torn write.
* Each op's location is the sector of the record that holds it. Garbage collection is
  FIFO: before the oldest sector is erased, the latest versions of the live keys located
  in it are copied forward as a new transaction. That includes keys whose transaction
  continues into newer sectors. If such a transaction's first part is later gone, its
  surviving records still replay correctly, because the copied values are newer. Deletes in
  the oldest sector can be dropped, since nothing older remains for them to hide. If
  there's no room for the copy (possible after power fails mid-reclamation), an idle
  sector is erased instead: one holding no latest op, and no record of any transaction that
  still has a latest op elsewhere (erasing a transaction's LAST record would orphan its
  earlier records). That's safe in any order. FIFO rotation moves cold data and levels
  wear; new sectors are taken from the least-worn free ones.
"""

from __future__ import annotations

import struct
import zlib
from typing import Optional

from flash import NUM_SECTORS, SECTOR_SIZE, FlashDevice

SEC_MAGIC, REC_MAGIC = b"FKVS", b"\xa5\x5a"
SEC_FMT = "<4sQI"                      # magic, sector_seq, erase_count   (+ crc32)
SEC_FIXED = struct.calcsize(SEC_FMT)
SEC_HDR = 32
REC_FMT = "<2sBHQ"                     # magic, flags, payload length, txn_seq (+ payload + crc32)
REC_HDR = struct.calcsize(REC_FMT)
REC_OVERHEAD = REC_HDR + 4
LAST = 1
PUT, DEL = 1, 2
RESERVE = 3                            # free sectors kept before a commit (a txn may need 2)


def _crc(b: bytes) -> int:
    return zlib.crc32(b) & 0xFFFFFFFF


def _enc_op(k: bytes, v: Optional[bytes]) -> bytes:
    if v is None:
        return struct.pack("<BBH", DEL, len(k), 0) + k
    return struct.pack("<BBH", PUT, len(k), len(v)) + k + v


def _decode(buf: bytes):
    i, ops = 0, []
    while i < len(buf):
        kind, kl, vl = struct.unpack_from("<BBH", buf, i)
        i += 4
        k = buf[i:i + kl]
        i += kl
        if kind == PUT:
            ops.append((k, buf[i:i + vl]))
            i += vl
        else:
            ops.append((k, None))
    return ops


class KV:
    def __init__(self, dev: FlashDevice):
        self.dev = dev
        self.committed: dict[bytes, bytes] = {}
        self.staged: dict[bytes, Optional[bytes]] = {}
        self.loc: dict[bytes, int] = {}          # live key -> sector of the record with its latest put
        self.tomb: dict[bytes, int] = {}         # deleted key -> sector of the record with its latest delete
        self.key_txn: dict[bytes, int] = {}      # key -> txn_seq holding its latest op (put or delete)
        self.txn_sectors: dict[int, set] = {}    # txn_seq -> sectors holding its records
        self.txn_live: dict[int, int] = {}       # txn_seq -> number of keys whose latest op it holds
        self.chain: list[int] = []               # log sectors, oldest first
        self.wear = [0] * NUM_SECTORS            # best-known erase counts
        self.active: Optional[int] = None        # sector being appended to (None = sealed)
        self.pos = 0
        self.next_sector_seq = 1
        self.next_txn_seq = 1
        self._recover()

    # ------------------------------------------------------------------ API
    def put(self, key: bytes, value: bytes) -> None:
        self._check(key, value)
        self.staged[bytes(key)] = bytes(value)

    def delete(self, key: bytes) -> None:
        self._check(key, b"")
        self.staged[bytes(key)] = None

    def get(self, key: bytes) -> Optional[bytes]:
        key = bytes(key)
        return self.staged[key] if key in self.staged else self.committed.get(key)

    def items(self) -> dict[bytes, bytes]:
        view = dict(self.committed)
        for k, v in self.staged.items():
            if v is None:
                view.pop(k, None)
            else:
                view[k] = v
        return view

    def commit(self) -> None:
        if not self.staged:
            return
        self._make_room()
        ops = list(self.staged.items())
        seq = self.next_txn_seq
        for (k, v), sector in zip(ops, self._append_txn(ops)):
            self._apply(k, v, sector, seq)
        self.staged.clear()

    # ------------------------------------------------------------------ log
    def _apply(self, k: bytes, v: Optional[bytes], sector: int, seq: int) -> None:
        old = self.key_txn.get(k)
        if old is not None:
            self.txn_live[old] -= 1
        self.key_txn[k] = seq
        self.txn_live[seq] = self.txn_live.get(seq, 0) + 1
        self.txn_sectors.setdefault(seq, set()).add(sector)
        if v is None:
            self.committed.pop(k, None)
            self.loc.pop(k, None)
            self.tomb[k] = sector
        else:
            self.committed[k] = v
            self.loc[k] = sector
            self.tomb.pop(k, None)

    def _free_sectors(self) -> list[int]:
        used = set(self.chain)
        return [s for s in range(NUM_SECTORS) if s not in used]

    def _new_sector(self) -> None:
        free = self._free_sectors()
        if not free:
            raise RuntimeError("flash full")
        s = min(free, key=lambda x: (self.wear[x], x))
        self.dev.erase(s)
        self.wear[s] += 1
        hdr = struct.pack(SEC_FMT, SEC_MAGIC, self.next_sector_seq, self.wear[s])
        self.dev.program(s * SECTOR_SIZE, hdr + struct.pack("<I", _crc(hdr)))
        self.next_sector_seq += 1
        self.chain.append(s)
        self.active, self.pos = s, SEC_HDR

    def _sectors_needed(self, ops) -> int:
        """How many fresh sectors writing `ops` as one transaction would consume."""
        room = SECTOR_SIZE - self.pos - REC_OVERHEAD if self.active is not None else -1
        used, fresh = 0, 0
        for k, v in ops:
            n = len(_enc_op(k, v))
            if used + n > room:
                fresh += 1
                room, used = SECTOR_SIZE - SEC_HDR - REC_OVERHEAD, 0
            used += n
        return fresh

    def _append_txn(self, ops) -> list[int]:
        """Write ops as one transaction (one or more records); returns each op's sector."""
        seq = self.next_txn_seq
        self.next_txn_seq += 1
        encoded = [_enc_op(k, v) for k, v in ops]
        locs, i = [], 0
        while i < len(encoded):
            if self.active is None or SECTOR_SIZE - self.pos < REC_OVERHEAD + len(encoded[i]):
                self._new_sector()
            room = SECTOR_SIZE - self.pos - REC_OVERHEAD
            j, size = i, 0
            while j < len(encoded) and size + len(encoded[j]) <= room:
                size += len(encoded[j])
                j += 1
            flags = LAST if j == len(encoded) else 0
            body = struct.pack(REC_FMT, REC_MAGIC, flags, size, seq) + b"".join(encoded[i:j])
            self.dev.program(self.active * SECTOR_SIZE + self.pos, body + struct.pack("<I", _crc(body)))
            self.pos += len(body) + 4
            locs += [self.active] * (j - i)
            i = j
        return locs

    def _idle(self, s: int) -> bool:
        """Safe to erase out of FIFO order: no latest op lives in s, and no transaction with a
        record in s still has a latest op anywhere (erasing its LAST record would make the
        whole transaction look unfinished)."""
        if s == self.active or s in self.loc.values() or s in self.tomb.values():
            return False
        return all(self.txn_live.get(t, 0) == 0 for t, secs in self.txn_sectors.items() if s in secs)

    def _erase_from_chain(self, s: int) -> None:
        for t in [t for t, secs in self.txn_sectors.items() if s in secs]:
            self.txn_sectors[t].discard(s)
            if not self.txn_sectors[t] and self.txn_live.get(t, 0) == 0:
                del self.txn_sectors[t]
                self.txn_live.pop(t, None)
        self.chain.remove(s)
        if self.active == s:
            self.active = None
        self.dev.erase(s)
        self.wear[s] += 1

    def _make_room(self) -> None:
        guard = 0
        while len(self._free_sectors()) < RESERVE:
            guard += 1
            if guard > 4 * NUM_SECTORS:
                raise RuntimeError("cannot reclaim space")
            victim = self.chain[0]
            live = [(k, self.committed[k]) for k, s in self.loc.items() if s == victim]
            if victim == self.active:
                self.active = None
            if live and self._sectors_needed(live) > len(self._free_sectors()):
                # no room to copy: reclaim a fully superseded sector instead (safe in any order)
                idle = [s for s in self.chain if self._idle(s)]
                if not idle:
                    raise RuntimeError("cannot reclaim space")
                self._erase_from_chain(idle[0])
                continue
            # FIFO: copy the oldest sector's live data forward, then erase it
            if live:
                seq = self.next_txn_seq
                for (k, v), sector in zip(live, self._append_txn(live)):
                    self._apply(k, v, sector, seq)
            for k in [k for k, s in self.tomb.items() if s == victim]:
                del self.tomb[k]           # nothing older remains for these deletes to hide
                t = self.key_txn.pop(k)
                self.txn_live[t] -= 1
            self._erase_from_chain(victim)

    # ------------------------------------------------------------------ recovery
    def _recover(self) -> None:
        sectors = []
        for s in range(NUM_SECTORS):
            raw = self.dev.read(s * SECTOR_SIZE, SEC_HDR)
            magic, sseq, wear = struct.unpack_from(SEC_FMT, raw)
            (crc,) = struct.unpack_from("<I", raw, SEC_FIXED)
            if magic == SEC_MAGIC and crc == _crc(raw[:SEC_FIXED]):
                sectors.append((sseq, s))
                self.wear[s] = wear
        if not sectors:                                  # blank chip or an unfinished format
            self._new_sector()
            return
        sectors.sort()
        self.chain = [s for _, s in sectors]
        self.next_sector_seq = sectors[-1][0] + 1
        pending_seq, pending, max_txn = None, [], 0
        for _, s in sectors:
            data = self.dev.read(s * SECTOR_SIZE, SECTOR_SIZE)
            pos, clean = SEC_HDR, True
            while pos < SECTOR_SIZE:
                if data.count(0xFF, pos) == SECTOR_SIZE - pos:
                    break                                # untouched free space
                if SECTOR_SIZE - pos < REC_OVERHEAD:
                    clean = False
                    break
                magic, flags, length, tseq = struct.unpack_from(REC_FMT, data, pos)
                end = pos + REC_HDR + length
                if magic != REC_MAGIC or end + 4 > SECTOR_SIZE or \
                        struct.unpack_from("<I", data, end)[0] != _crc(data[pos:end]):
                    clean = False                        # torn or garbage: seal this sector
                    break
                max_txn = max(max_txn, tseq)
                if tseq != pending_seq:
                    pending_seq, pending = tseq, []      # drop any unfinished transaction
                pending += [(k, v, s) for k, v in _decode(data[pos + REC_HDR:end])]
                if flags & LAST:
                    for k, v, sec in pending:
                        self._apply(k, v, sec, tseq)
                    pending_seq, pending = None, []
                pos = end + 4
            if s == self.chain[-1]:
                self.active, self.pos = (s, pos) if clean else (None, 0)
        self.next_txn_seq = max_txn + 1

    @staticmethod
    def _check(key, value) -> None:
        if not isinstance(key, (bytes, bytearray)) or not 1 <= len(key) <= 32:
            raise ValueError("key must be 1..32 bytes")
        if not isinstance(value, (bytes, bytearray)) or len(value) > 256:
            raise ValueError("value must be 0..256 bytes")
