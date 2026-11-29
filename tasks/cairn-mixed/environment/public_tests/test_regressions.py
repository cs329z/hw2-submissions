import tempfile
import json
import struct
import zlib
import os
import sys
import subprocess
import unittest
from pathlib import Path

from cairn import Closed, Conflict, Corruption, Store


class Regressions(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "db"
        self.s = Store(self.path)
        self.addCleanup(self.s.close)

    def write(self, **values):
        t = self.s.begin()
        for key, value in values.items():
            t.put(key, value)
        return t.commit()

    def test_round_trip_and_own_writes(self):
        t = self.s.begin()
        t.put("a", "one")
        self.assertEqual(t.get("a"), "one")
        t.delete("a")
        self.assertIsNone(t.get("a"))
        self.assertEqual(t.commit(), 1)
        self.assertEqual(Store(self.path).begin().scan(), [])

    def test_external_commit_refresh(self):
        other = Store(self.path)
        self.addCleanup(other.close)
        self.write(a="new")
        self.assertEqual(other.begin().get("a"), "new")

    def test_read_only_old_snapshot(self):
        self.write(a="old")
        old = self.s.begin()
        self.write(a="new")
        self.s.compact()
        self.assertEqual(old.get("a"), "old")
        self.assertEqual(old.commit(), 1)

    def test_disjoint_writers_are_allowed(self):
        a, b = self.s.begin(), self.s.begin()
        a.put("left", "1")
        b.put("right", "2")
        self.assertEqual(a.commit(), 1)
        self.assertEqual(b.commit(), 2)

    def test_empty_range_phantom_conflicts(self):
        a = self.s.begin()
        self.assertEqual(a.scan("jobs/", "jobs0", limit=0), [])
        self.write(**{"jobs/new": "ready"})
        a.put("summary", "0")
        with self.assertRaises(Conflict):
            a.commit()

    def test_torn_wal_is_repaired_before_append(self):
        self.write(a="before")
        wal = self.path / "wal.0"
        clean = wal.read_bytes()
        with wal.open("ab") as out:
            out.write(b"\x00\x00\x00")
        reopened = Store(self.path)
        self.addCleanup(reopened.close)
        self.assertEqual(wal.read_bytes(), clean)
        t = reopened.begin()
        t.put("b", "after")
        t.commit()
        self.assertEqual(Store(self.path).begin().scan(), [("a", "before"), ("b", "after")])

    def test_transaction_lifecycle(self):
        t = self.s.begin()
        t.rollback()
        with self.assertRaises(Closed):
            t.get("a")
        with self.assertRaises(Closed):
            t.commit()

    def test_bad_refresh_can_be_retried_after_operator_repair(self):
        self.write(a="old")
        wal = self.path / "wal.0"
        prefix = wal.read_bytes()
        def encoded(obj):
            payload = json.dumps(obj).encode()
            return struct.pack(">II", len(payload), zlib.crc32(payload)) + payload
        valid = encoded({"sequence": 2, "writes": [["b", "new"]]})
        bad = encoded({"sequence": 4, "writes": [["c", "gap"]]})
        wal.write_bytes(prefix + valid + bad)
        with self.assertRaises(Corruption):
            self.s.begin()
        wal.write_bytes(prefix + valid)
        t = self.s.begin()
        self.assertEqual(t.snapshot, 2)
        self.assertEqual(t.scan(), [("a", "old"), ("b", "new")])
        t.rollback()

    def test_repeated_invalid_generation_errors(self):
        self.write(a="old")
        manifest = self.path / "MANIFEST"
        original = manifest.read_bytes()
        manifest.write_text('{"generation":999}')
        for _ in range(3):
            with self.assertRaises(Corruption):
                self.s.begin()
        manifest.write_bytes(original)
        self.assertEqual(self.s.begin().get("a"), "old")

    def test_manifest_identity_after_external_compaction(self):
        self.write(a="old")
        manifest = self.path / "MANIFEST"
        stat = manifest.stat()
        code = ('import sys; from cairn import Store; s=Store(sys.argv[1]); '
                't=s.begin(); t.put("a","new"); t.commit(); s.compact()')
        subprocess.run([sys.executable, "-c", code, str(self.path)], check=True,
                       capture_output=True, text=True, timeout=10)
        generation = json.loads(manifest.read_text())["generation"]
        payload = json.dumps({"generation":generation},separators=(",",":")).encode()
        replacement = self.path / "replacement"
        replacement.write_bytes(payload+b" "*(stat.st_size-len(payload)))
        os.utime(replacement,ns=(stat.st_atime_ns,stat.st_mtime_ns))
        os.replace(replacement,manifest)
        self.assertEqual(self.s.begin().get("a"), "new")

    def test_sparse_scans_keep_old_snapshots_and_own_writes(self):
        self.write(a="A",b="B",c="C")
        old = self.s.begin()
        t = self.s.begin()
        for key in ("a","b","c"):
            t.delete(key)
        t.put("z","Z")
        t.commit()
        self.s.compact()
        self.assertEqual(self.s.begin().scan(limit=1),[("z","Z")])
        self.assertEqual(old.scan(limit=2),[("a","A"),("b","B")])
        old.delete("a")
        old.put("bb","own")
        self.assertEqual(old.scan(limit=2),[("b","B"),("bb","own")])
        old.rollback()


if __name__ == "__main__":
    unittest.main()
