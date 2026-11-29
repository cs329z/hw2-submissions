"""Outcome tests. Fixtures and the history model do not use Cairn internals.

Local: python3 tests/test_outputs.py --package-root solution
Harbor: test.sh uses /app. Only documented files/APIs are observed.
"""
import argparse
import json
import os
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import unittest
import zlib
from pathlib import Path

PACKAGE_ROOT = None
SCALE_RESULTS = []


def frame(obj, pretty=False):
    payload = json.dumps(obj, ensure_ascii=False, indent=2 if pretty else None).encode()
    return struct.pack(">II", len(payload), zlib.crc32(payload)) + payload


def unpack(raw):
    objects = []
    while raw:
        assert len(raw) >= 8, "short independent frame header"
        size, checksum = struct.unpack(">II", raw[:8])
        assert 1 <= size <= 8388608 and len(raw) >= 8 + size
        payload, raw = raw[8:8+size], raw[8+size:]
        assert zlib.crc32(payload) == checksum
        objects.append(json.loads(payload.decode("utf-8")))
    return objects


def disk_state(path):
    """Independent reader: no imports from the submitted implementation."""
    generation = json.loads((path / "MANIFEST").read_text())["generation"]
    snaps = unpack((path / f"snapshot.{generation}").read_bytes())
    assert len(snaps) == 1 and set(snaps[0]) == {"sequence", "entries"}
    seq = snaps[0]["sequence"]
    state = {}
    previous = None
    for key, version, value in snaps[0]["entries"]:
        assert previous is None or previous < key
        assert type(version) is int and 1 <= version <= seq
        assert value is None or type(value) is str
        state[key] = (version, value)
        previous = key
    for obj in unpack((path / f"wal.{generation}").read_bytes()):
        assert set(obj) == {"sequence", "writes"}
        assert obj["sequence"] == seq + 1
        assert obj["writes"] and obj["writes"] == sorted(obj["writes"])
        assert len({row[0] for row in obj["writes"]}) == len(obj["writes"])
        seq += 1
        for key, value in obj["writes"]:
            assert type(key) is str and (value is None or type(value) is str)
            state[key] = (seq, value)
    return generation, seq, state


def files(path):
    return {p.name: p.read_bytes() for p in path.iterdir() if p.is_file() and p.name != "LOCK"}


class CairnTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / "db"

    def store(self, path=None):
        s = Store(path or self.path)
        self.addCleanup(s.close)
        return s

    def write(self, s, writes):
        t = s.begin()
        for key, value in writes.items():
            if value is None:
                t.delete(key)
            else:
                t.put(key, value)
        return t.commit()

    def view(self, s):
        t = s.begin()
        result = t.scan()
        t.rollback()
        return result

    def child(self, code, *, hook=None, path=None, timeout=20):
        env = os.environ.copy()
        env["PYTHONPATH"] = str(PACKAGE_ROOT)
        env.pop("CAIRN_CRASH_AT", None)
        if hook:
            env["CAIRN_CRASH_AT"] = hook
        return subprocess.run([sys.executable, "-c", code, str(path or self.path)],
                              cwd=self.root, env=env, capture_output=True, text=True,
                              timeout=timeout)

    def fixture(self, seq=0, entries=None, records=(), generation=7, tail=b""):
        self.path.mkdir()
        (self.path / "MANIFEST").write_text(json.dumps({"generation": generation}))
        (self.path / f"snapshot.{generation}").write_bytes(
            frame({"sequence": seq, "entries": entries or []}, pretty=True))
        (self.path / f"wal.{generation}").write_bytes(b"".join(frame(r, True) for r in records) + tail)

    def assert_corrupt_unchanged(self):
        before = files(self.path)
        with self.assertRaises(Corruption):
            Store(self.path)
        self.assertEqual(files(self.path), before, "corruption handling changed evidence")

    def test_roundtrip_binary_strings_and_copied_files(self):
        s = self.store()
        expected = {"": "", "nul\0key": "a\0b\nc", "é": "雪" * 2000, "x": "a" * 262144}
        self.assertEqual(self.write(s, expected), 1)
        self.assertEqual(self.view(self.store()), sorted(expected.items()))
        _, seq, state = disk_state(self.path)
        self.assertEqual(seq, 1)
        self.assertEqual(state, {k: (1, v) for k, v in expected.items()})
        copy = self.root / "copy"
        copy.mkdir()
        g = json.loads((self.path / "MANIFEST").read_text())["generation"]
        for name in ("MANIFEST", f"snapshot.{g}", f"wal.{g}"):
            shutil.copyfile(self.path / name, copy / name)
        result = self.child(
            'import json,sys; from cairn import Store; print(json.dumps(Store(sys.argv[1]).begin().scan()))',
            path=copy)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), [list(x) for x in sorted(expected.items())])

    def test_overlay_order_limit_and_readonly_sequence(self):
        s = self.store()
        self.write(s, {"a": "0", "b": "1", "c": "2", "z": "3"})
        old = s.begin()
        self.write(s, {"a": "new"})
        self.assertEqual(old.commit(), 1)
        t = s.begin()
        t.delete("a")
        t.put("b", "changed")
        t.put("bb", "insert")
        t.put("b", "last")
        self.assertEqual(t.scan("a", "z", 2), [("b", "last"), ("bb", "insert")])
        self.assertEqual(t.scan("z", "a"), [])
        self.assertEqual(t.scan(limit=0), [])
        self.assertIsNone(t.get("a"))
        self.assertEqual(t.commit(), 3)
        self.assertEqual(self.write(s, {"a": None, "b": "last"}), 4)
        self.assertEqual(s.begin().snapshot, 4)

    def test_snapshot_survives_external_compactions(self):
        s, other = self.store(), self.store()
        self.write(s, {"a": "old", "b": "stay"})
        old = s.begin()
        self.write(other, {"a": "new", "b": None, "c": "new"})
        other.compact()
        self.write(other, {"a": "newer"})
        other.compact()
        self.assertEqual(old.get("a"), "old")
        self.assertEqual(old.scan(), [("a", "old"), ("b", "stay")])
        old.put("own", "yes")
        self.assertEqual(old.get("own"), "yes")
        self.assertEqual(old.scan("own"), [("own", "yes")])
        with self.assertRaises(Conflict):
            old.commit()
        self.assertEqual(self.view(s), [("a", "newer"), ("c", "new")])

    def test_point_absent_blind_and_disjoint_conflicts(self):
        s, other = self.store(), self.store()
        self.write(s, {"x": "A"})
        absent, blind, disjoint = s.begin(), s.begin(), s.begin()
        self.assertIsNone(absent.get("missing"))
        absent.put("result", "0")
        blind.put("x", "B")
        disjoint.put("unrelated", "ok")
        self.write(other, {"missing": None, "x": "A"})
        other.compact()
        for t in (absent, blind):
            with self.assertRaises(Conflict):
                t.commit()
        self.assertEqual(disjoint.commit(), 3)
        self.assertIsNone(s.begin().get("result"))

    def test_aba_and_delete_history_survive_compaction(self):
        s = self.store()
        self.write(s, {"x": "A"})
        a, b = s.begin(), s.begin()
        a.get("x")
        b.scan("p/", "p0")
        a.put("a_result", "old")
        b.put("b_result", "empty")
        self.write(s, {"x": "B", "p/new": "1"})
        self.write(s, {"x": "A", "p/new": None})
        s.compact()
        _, seq, state = disk_state(self.path)
        self.assertEqual((seq, state["p/new"]), (3, (3, None)))
        for t in (a, b):
            with self.assertRaises(Conflict):
                t.commit()

    def test_ranges_boundaries_limits_and_own_read_dependencies(self):
        for start, stop, limit, key, conflict in [
            ("b", "d", 0, "c", True), ("b", "d", 1, "cz", True),
            ("b", "d", None, "b", True), ("b", "d", None, "d", False),
            ("b", "d", None, "a", False), ("d", "b", None, "c", False),
            ("d", None, 0, "z", True), ("b", "b", None, "b", False),
        ]:
            with self.subTest(start=start, stop=stop, limit=limit, key=key):
                s = self.store(self.root / f"case{len(list(self.root.iterdir()))}")
                self.write(s, {"b": "first", "c": "second"})
                t = s.begin()
                t.scan(start, stop, limit)
                t.put("output", "ok")
                self.write(s, {key: None})
                if conflict:
                    with self.assertRaises(Conflict):
                        t.commit()
                else:
                    self.assertEqual(t.commit(), 3)

    def test_lifecycle_failure_atomicity_and_store_close(self):
        s, other = self.store(), self.store()
        a, b = s.begin(), s.begin()
        a.put("x", "1")
        b.put("x", "2")
        b.put("must_not_leak", "2")
        a.commit()
        with self.assertRaises(Conflict):
            b.commit()
        for t in (a, b):
            for action in (lambda: t.get("x"), lambda: t.put("q", "x"),
                           lambda: t.delete("x"), lambda: t.scan(), t.commit, t.rollback):
                with self.assertRaises(Closed):
                    action()
        self.assertEqual(b.snapshot, 0)
        self.assertEqual(other.begin().snapshot, 1)
        self.assertIsNone(other.begin().get("must_not_leak"))
        pending = s.begin()
        pending.put("lost", "value")
        s.close()
        s.close()
        for action in (s.begin, s.compact, pending.commit, pending.rollback,
                       lambda: pending.get("lost")):
            with self.assertRaises(Closed):
                action()
        self.assertIsNone(other.begin().get("lost"))
        rolled = other.begin()
        rolled.put("never", "yes")
        rolled.rollback()
        with self.assertRaises(Closed):
            rolled.scan()
        self.assertIsNone(other.begin().get("never"))

    def test_independently_written_fixture_and_orphans(self):
        self.fixture(4, [["a", 2, "old"], ["gone", 4, None]], [
            {"sequence": 5, "writes": [["a", "new"], ["z", "雪"]]},
            {"sequence": 6, "writes": [["z", None]]},
        ])
        (self.path / "snapshot.8").write_bytes(b"abandoned corrupt snapshot")
        (self.path / "wal.8").write_bytes(b"abandoned corrupt WAL")
        (self.path / "MANIFEST.tmp").write_bytes(b"incomplete manifest")
        s = self.store()
        self.assertEqual(self.view(s), [("a", "new")])
        t = s.begin()
        self.assertEqual(t.snapshot, 6)
        t.put("b", "7")
        self.assertEqual(t.commit(), 7)
        s.compact()
        g, seq, state = disk_state(self.path)
        self.assertEqual((g, seq), (8, 7))
        self.assertEqual(state, {"a": (5, "new"), "gone": (4, None), "z": (6, None), "b": (7, "7")})
        self.assertEqual(set(p.name for p in self.path.iterdir()), {"LOCK", "MANIFEST", "snapshot.8", "wal.8"})

    def test_every_cut_in_final_frame_is_repaired(self):
        record = frame({"sequence": 2, "writes": [["a", "changed"], ["b", "atomic"]]})
        for cut in range(1, len(record)):
            path = self.root / f"cut{cut}"
            s = self.store(path)
            self.write(s, {"a": "original"})
            wal = path / "wal.0"
            clean = wal.read_bytes()
            with wal.open("ab") as out:
                out.write(record[:cut])
            reopened = self.store(path)
            self.assertEqual(wal.read_bytes(), clean, f"tail not repaired at cut {cut}")
            self.assertEqual(self.view(reopened), [("a", "original")])
            self.assertEqual(self.write(reopened, {"c": "after"}), 2)
            self.assertEqual(self.view(self.store(path)), [("a", "original"), ("c", "after")])

    def test_bad_checksums_are_not_torn_tails(self):
        self.fixture(records=[{"sequence": 1, "writes": [["a", "ok"]]}])
        wal = self.path / "wal.7"
        good = wal.read_bytes()
        bad = bytearray(frame({"sequence": 2, "writes": [["b", "bad"]]}))
        bad[7] ^= 1  # Keep valid JSON; only the declared checksum is wrong.
        for tail in (b"", b"\0\0"):
            with self.subTest(tail=tail):
                wal.write_bytes(good + bad + tail)
                self.assert_corrupt_unchanged()

    def test_invalid_length_and_json_are_corruption(self):
        self.fixture()
        wal = self.path / "wal.7"
        for raw in (struct.pack(">II", 0, 0), struct.pack(">II", 8388609, 0),
                    struct.pack(">II", 1, zlib.crc32(b"{")) + b"{",
                    struct.pack(">II", 1, zlib.crc32(b"\xff")) + b"\xff"):
            with self.subTest(raw=raw):
                wal.write_bytes(raw)
                self.assert_corrupt_unchanged()

    def test_complete_wal_schema_and_sequence_errors(self):
        self.fixture()
        wal = self.path / "wal.7"
        invalid = [
            {"sequence": 2, "writes": [["a", "x"]]},
            {"sequence": True, "writes": [["a", "x"]]},
            {"sequence": 1, "writes": []},
            {"sequence": 1, "writes": [["b", "1"], ["a", "2"]]},
            {"sequence": 1, "writes": [["a", "1"], ["a", "2"]]},
            {"sequence": 1, "writes": [["a", 123]]},
            {"sequence": 1, "writes": [[4, "x"]]},
            {"sequence": 1, "writes": [["a"]]},
            {"sequence": 1, "writes": [["a", "x"]], "extra": True},
            {"sequence": 1}, [],
        ]
        for obj in invalid:
            with self.subTest(obj=obj):
                wal.write_bytes(frame(obj) + b"\x00\x00")
                self.assert_corrupt_unchanged()

    def test_published_snapshot_schema_and_missing_files(self):
        self.fixture()
        snap = self.path / "snapshot.7"
        good = snap.read_bytes()
        invalid = [
            {"sequence": False, "entries": []},
            {"sequence": 1, "entries": [["a", 2, "x"]]},
            {"sequence": 1, "entries": [["a", 0, None]]},
            {"sequence": 1, "entries": [["b", 1, "x"], ["a", 1, "x"]]},
            {"sequence": 1, "entries": [["a", 1, "x"], ["a", 1, "x"]]},
            {"sequence": 1, "entries": [["a", 1, 4]]},
            {"sequence": -1, "entries": []},
            {"sequence": 0}, {"sequence": 0, "entries": {}, "extra": 1},
        ]
        for obj in invalid:
            with self.subTest(obj=obj):
                snap.write_bytes(frame(obj))
                self.assert_corrupt_unchanged()
        for raw in (good[:-1], good + b"x", good + good, b""):
            snap.write_bytes(raw)
            self.assert_corrupt_unchanged()
        snap.write_bytes(good)
        snap.unlink()
        self.assert_corrupt_unchanged()
        snap.write_bytes(good)
        (self.path / "wal.7").unlink()
        self.assert_corrupt_unchanged()

    def test_manifest_corruption_never_falls_back(self):
        self.fixture()
        manifest = self.path / "MANIFEST"
        for raw in (b"{", b'{}', b'{"generation":true}', b'{"generation":-1}',
                    b'{"generation":8}', b'{"generation":7,"extra":0}', b'\xff'):
            manifest.write_bytes(raw)
            self.assert_corrupt_unchanged()
        manifest.unlink()
        self.assert_corrupt_unchanged()

    def test_live_handle_reloads_after_independent_wal_append(self):
        s = self.store()
        t = s.begin()
        t.get("external")
        t.put("result", "stale")
        with (self.path / "wal.0").open("ab") as out:
            out.write(frame({"sequence": 1, "writes": [["external", "new"]]}))
        self.assertEqual(s.begin().get("external"), "new")
        with self.assertRaises(Conflict):
            t.commit()

    def test_commit_crashes_are_atomic_and_appendable(self):
        for hook, durable in (("commit.partial", False), ("commit.durable", True)):
            with self.subTest(hook=hook):
                path = self.root / hook
                s = self.store(path)
                self.write(s, {"a": "old", "keep": "yes"})
                baseline = (path / "wal.0").read_bytes()
                code = ('import sys; from cairn import Store; s=Store(sys.argv[1]); '
                        't=s.begin(); t.put("a","new"); t.put("b","atomic"); '
                        't.delete("keep"); t.commit()')
                result = self.child(code, hook=hook, path=path)
                self.assertEqual(result.returncode, 86, result.stderr)
                raw = (path / "wal.0").read_bytes()
                self.assertTrue(raw.startswith(baseline))
                self.assertGreater(len(raw), len(baseline), "hook skipped required disk writes")
                if durable:
                    self.assertEqual(len(unpack(raw)), 2)
                else:
                    tail = raw[len(baseline):]
                    size = struct.unpack(">I", tail[:4])[0]
                    self.assertEqual(len(tail), (size + 8) // 2)
                reopened = self.store(path)
                expected = [("a", "new"), ("b", "atomic")] if durable else [("a", "old"), ("keep", "yes")]
                self.assertEqual(self.view(reopened), expected)
                self.assertEqual(self.write(reopened, {"after": "ok"}), 3 if durable else 2)
                reopened.compact()
                self.assertEqual(self.view(self.store(path)), sorted(expected + [("after", "ok")]))

    def test_each_compaction_crash_and_recovery_chain(self):
        for hook in ("compact.snapshot", "compact.ready", "compact.publish", "compact.cleanup"):
            with self.subTest(hook=hook):
                path = self.root / hook
                live = self.store(path)
                self.write(live, {"a": "1", "gone": None})
                old = live.begin()
                old.get("a")
                self.write(live, {"a": "2"})
                lock_inode = (path / "LOCK").stat().st_ino
                result = self.child('import sys; from cairn import Store; Store(sys.argv[1]).compact()',
                                    hook=hook, path=path)
                self.assertEqual(result.returncode, 86, result.stderr)
                generation = json.loads((path / "MANIFEST").read_text())["generation"]
                self.assertEqual(generation, 0 if hook in ("compact.snapshot", "compact.ready") else 1)
                self.assertEqual(unpack((path / "snapshot.1").read_bytes())[0]["sequence"], 2)
                if hook != "compact.snapshot":
                    self.assertEqual((path / "wal.1").read_bytes(), b"")
                self.assertEqual(self.view(live), [("a", "2")])
                self.assertEqual(old.get("a"), "1")
                old.put("summary", "stale")
                with self.assertRaises(Conflict):
                    old.commit()
                self.assertEqual(self.write(live, {"after": "3"}), 3)
                live.compact()
                g, seq, state = disk_state(path)
                self.assertEqual(seq, 3)
                self.assertEqual(state["gone"], (1, None))
                self.assertEqual((path / f"wal.{g}").read_bytes(), b"")
                self.assertEqual(set(p.name for p in path.iterdir()),
                                 {"LOCK", "MANIFEST", f"snapshot.{g}", f"wal.{g}"})
                self.assertEqual((path / "LOCK").stat().st_ino, lock_inode)

    def test_generated_overlapping_histories(self):
        """A separate in-memory model tracks full histories, not disk internals."""
        for seed in (17, 3109, 82021, 60101, 100003):
            rng = random.Random(seed)
            path = self.root / f"history{seed}"
            stores = [self.store(path), self.store(path)]
            state, versions, seq, pending = {}, {}, 0, []
            keys = ["", "a", "b", "ba", "bb", "c", "z", "雪", "nul\0key", "é"] + [f"k/{i:03d}" for i in range(30)]
            for step in range(2400):
                choice = rng.randrange(10)
                if not pending or (choice < 3 and len(pending) < 9):
                    pending.append({"t": rng.choice(stores).begin(), "seq": seq,
                                    "data": dict(state), "writes": {}, "reads": set(), "ranges": []})
                elif choice == 3:
                    rng.choice(stores).compact()
                else:
                    record = rng.choice(pending)
                    t, writes = record["t"], record["writes"]
                    key = rng.choice(keys)
                    if choice == 4:
                        expected = writes.get(key, record["data"].get(key))
                        self.assertEqual(t.get(key), expected, (seed, step))
                        record["reads"].add(key)
                    elif choice == 5:
                        value = rng.choice([None, "", "same", str(step), "nul\0雪"])
                        writes[key] = value
                        t.delete(key) if value is None else t.put(key, value)
                    elif choice == 6:
                        start, stop = rng.choice(keys), rng.choice(keys + [None])
                        limit = rng.choice([None, 0, 1, 3])
                        merged = {**record["data"], **writes}
                        expected = [(k, v) for k, v in sorted(merged.items())
                                    if v is not None and k >= start and (stop is None or k < stop)]
                        if limit is not None:
                            expected = expected[:limit]
                        self.assertEqual(t.scan(start, stop, limit), expected, (seed, step))
                        record["ranges"].append((start, stop))
                    elif choice == 7:
                        t.rollback()
                        pending.remove(record)
                    else:
                        conflict = bool(writes) and any(
                            version > record["seq"] and (
                                k in record["reads"] or k in writes or any(
                                    k >= lo and (hi is None or k < hi) for lo, hi in record["ranges"]))
                            for k, version in versions.items())
                        if conflict:
                            with self.assertRaises(Conflict, msg=f"seed={seed} step={step}"):
                                t.commit()
                        else:
                            expected_seq = record["seq"]
                            if writes:
                                seq += 1
                                expected_seq = seq
                                state.update(writes)
                                versions.update({k: seq for k in writes})
                            self.assertEqual(t.commit(), expected_seq, (seed, step))
                        pending.remove(record)
            for record in pending:
                record["t"].rollback()
            self.assertEqual(self.view(self.store(path)), sorted((k, v) for k, v in state.items() if v is not None))
            _, disk_seq, disk = disk_state(path)
            self.assertEqual(disk_seq, seq)
            self.assertEqual(disk, {k: (versions[k], v) for k, v in state.items()})

    def spawn(self, code, path, *args):
        env = os.environ.copy()
        env["PYTHONPATH"] = str(PACKAGE_ROOT)
        env.pop("CAIRN_CRASH_AT", None)
        p = subprocess.Popen([sys.executable, "-c", code, str(path), *map(str, args)],
                             cwd=self.root, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             text=True)
        def cleanup():
            if p.poll() is None:
                p.kill()
            p.communicate()
        self.addCleanup(cleanup)
        return p

    def wait_files(self, paths):
        deadline = time.monotonic() + 10
        while not all(p.exists() for p in paths):
            if time.monotonic() > deadline:
                self.fail("workers did not reach barrier; possible lifetime writer lock")
            time.sleep(0.01)

    def finish(self, p):
        out, err = p.communicate(timeout=25)
        self.assertEqual(p.returncode, 0, err + out)
        return out

    def test_simultaneous_disjoint_processes_no_lost_commits(self):
        self.store()
        workers = 8
        code = '''
import pathlib,sys,time
from cairn import Store
path, index, barrier = pathlib.Path(sys.argv[1]), sys.argv[2], pathlib.Path(sys.argv[3])
s=Store(path); t=s.begin(); t.put("worker/"+index,index)
(barrier/(index+".ready")).touch()
deadline=time.monotonic()+15
while not (barrier/"go").exists():
    if time.monotonic()>deadline: raise RuntimeError("barrier timeout")
    time.sleep(.005)
print(t.commit())
'''
        barrier = self.root / "barrier"
        barrier.mkdir()
        procs = [self.spawn(code, self.path, i, barrier) for i in range(workers)]
        self.wait_files([barrier / f"{i}.ready" for i in range(workers)])
        (barrier / "go").touch()
        sequences = [int(self.finish(p).strip()) for p in procs]
        self.assertEqual(sorted(sequences), list(range(1, workers+1)))
        self.assertEqual(self.view(self.store()), [(f"worker/{i}", str(i)) for i in range(workers)])
        self.assertEqual(disk_state(self.path)[1], workers)

    def test_process_conflicts_after_external_compaction(self):
        s = self.store()
        self.write(s, {"a": "old"})
        barrier = self.root / "barrier"
        barrier.mkdir()
        code = '''
import pathlib,sys,time
from cairn import Store,Conflict
s=Store(sys.argv[1]); b=pathlib.Path(sys.argv[2]); t=s.begin()
assert t.get("a")=="old"
assert t.scan("jobs/","jobs0",0)==[]
(b/"ready").touch()
deadline=time.monotonic()+15
while not (b/"go").exists():
    if time.monotonic()>deadline: raise RuntimeError("barrier timeout")
    time.sleep(.005)
assert t.get("a")=="old"
t.put("derived","old")
try: t.commit()
except Conflict: print("conflict")
else: raise AssertionError("stale transaction committed")
u=s.begin(); assert u.get("a")=="new"; u.put("fresh","ok"); assert u.commit()==4
'''
        p = self.spawn(code, self.path, barrier)
        self.wait_files([barrier / "ready"])
        self.write(s, {"a": "new", "jobs/transient": "1"})
        self.write(s, {"jobs/transient": None})
        s.compact()
        (barrier / "go").touch()
        self.assertEqual(self.finish(p).strip(), "conflict")
        self.assertIsNone(s.begin().get("derived"))
        self.assertEqual(s.begin().get("fresh"), "ok")

    def test_counter_processes_with_concurrent_compaction(self):
        s = self.store()
        self.write(s, {"counter": "0"})
        code = '''
import sys,time
from cairn import Store,Conflict
s=Store(sys.argv[1]); worker=int(sys.argv[2]); count=int(sys.argv[3])
for i in range(count):
    for retry in range(2000):
        t=s.begin(); n=int(t.get("counter")); t.put("counter",str(n+1))
        t.put("receipt/%d/%d"%(worker,i),str(n+1))
        try: t.commit(); break
        except Conflict: time.sleep(.0005)
    else: raise RuntimeError("retry budget exhausted")
    if i%7==0: s.compact()
'''
        workers, count = 4, 24
        procs = [self.spawn(code, self.path, i, count) for i in range(workers)]
        for p in procs:
            self.finish(p)
        result = dict(self.view(s))
        self.assertEqual(result.pop("counter"), str(workers * count))
        self.assertEqual(len(result), workers * count)
        self.assertEqual(sorted(map(int, result.values())), list(range(1, workers*count+1)))
        self.assertEqual(disk_state(self.path)[1], 1 + workers*count)

    def test_live_cached_corruption_preserves_files_and_recovers_after_repair(self):
        s = self.store()
        self.write(s, {"a": "before"})
        wal = self.path / "wal.0"
        original = wal.read_bytes()
        bad = bytearray(frame({"sequence": 2, "writes": [["b", "bad"]]}))
        bad[7] ^= 1
        wal.write_bytes(original + bad + b"\0\0")
        before = files(self.path)
        with self.assertRaises(Corruption):
            s.begin()
        self.assertEqual(files(self.path), before)
        wal.write_bytes(original)
        self.assertEqual(self.view(s), [("a", "before")])
        self.assertEqual(self.write(s, {"a": "after"}), 2)

    def test_live_cached_same_size_edit_is_not_silently_ignored(self):
        s = self.store()
        self.write(s, {"a": "valid"})
        wal = self.path / "wal.0"
        original = wal.read_bytes()
        changed = bytearray(original)
        changed[7] ^= 1
        wal.write_bytes(changed)
        stat = wal.stat()
        # Explicit timestamp bump avoids depending on filesystem clock resolution.
        os.utime(wal, ns=(stat.st_atime_ns, stat.st_mtime_ns+1000000))
        before = files(self.path)
        with self.assertRaises(Corruption):
            s.begin()
        self.assertEqual(files(self.path), before)
        wal.write_bytes(original)
        self.assertEqual(s.begin().get("a"), "valid")

    def test_failed_refresh_with_valid_prefix_recovers_after_repair(self):
        s = self.store()
        self.write(s, {"a": "old"})
        old = s.begin()
        self.assertEqual(old.get("a"), "old")
        wal = self.path / "wal.0"
        prefix = wal.read_bytes()
        committed = frame({"sequence": 2, "writes": [["b", "new"]]})
        for malformed in (
            {"sequence": 4, "writes": [["c", "gap"]]},
            {"sequence": 3, "writes": [["c", "one"], ["c", "duplicate"]]},
        ):
            with self.subTest(malformed=malformed):
                bad = prefix + committed + frame(malformed) + b"\0\0"
                wal.write_bytes(bad)
                before = files(self.path)
                with self.assertRaises(Corruption):
                    s.begin()
                self.assertEqual(files(self.path), before)
                # The committed prefix is kept; only the bad suffix is removed.
                wal.write_bytes(prefix + committed)
                t = s.begin()
                self.assertEqual(t.snapshot, 2)
                self.assertEqual(t.scan(), [("a", "old"), ("b", "new")])
                t.rollback()
                self.assertEqual(old.get("a"), "old")
                self.assertIsNone(old.get("b"))
                # Restore the original complete prefix for the next subcase.
                wal.write_bytes(prefix)
                self.assertEqual(self.view(s), [("a", "old")])
        old.rollback()
        self.assertEqual(self.write(s, {"after": "ok"}), 2)

    def test_old_roots_ranges_and_buffered_overlays_across_rotations(self):
        s, other = self.store(), self.store()
        self.write(s, {"a": "A", "c": "C", "e": "E"})
        old = s.begin()
        old.put("b", "B")
        old.delete("c")
        old.put("e", "own")
        self.assertEqual(old.scan("b", "f", 2), [("b", "B"), ("e", "own")])
        self.write(other, {"c": None, "d": "external", "e": "E"})
        other.compact()
        self.assertEqual(old.scan(), [("a", "A"), ("b", "B"), ("e", "own")])
        self.write(other, {"d": None})
        other.compact()
        with self.assertRaises(Conflict):
            old.commit()
        self.assertEqual(self.view(s), [("a", "A"), ("e", "E")])

    def _scale(self, scenario):
        driver = Path(__file__).with_name("scale_workloads.py")
        for seed in (314159, 92011):
            with self.subTest(scenario=scenario, seed=seed):
                env = os.environ.copy()
                env.pop("CAIRN_CRASH_AT", None)
                result = subprocess.run(
                    [sys.executable, str(driver), "--package-root", str(PACKAGE_ROOT),
                     "--scenario", scenario, "--seed", str(seed)],
                    capture_output=True, text=True, cwd=self.root, env=env, timeout=90)
                try:
                    report = json.loads(result.stdout)
                except ValueError:
                    self.fail(f"scale worker returned invalid output: {result.stdout}\n{result.stderr}")
                SCALE_RESULTS.append(report)
                print(json.dumps(report), flush=True)
                self.assertEqual(result.returncode, 0, json.dumps(report, indent=2) + result.stderr)
                self.assertTrue(report["passed"])

    def test_scale_snapshots(self):
        self._scale("snapshots")

    def test_scale_journal(self):
        self._scale("journal")

    def test_scale_scans(self):
        self._scale("scans")

    def test_scale_predicates(self):
        self._scale("predicates")

    def test_scale_reclamation(self):
        self._scale("reclamation")

    def test_scale_wide_snapshots(self):
        self._scale("wide_snapshots")

    def test_scale_deep_predicates(self):
        self._scale("deep_predicates")

    def test_scale_straddled_ranges(self):
        self._scale("straddled_ranges")

    def test_scale_sparse_visibility(self):
        self._scale("sparse_visibility")

    def test_scale_buffered_scans(self):
        self._scale("buffered_scans")

    def test_repeated_missing_published_generation_never_falls_back(self):
        s = self.store()
        self.write(s, {"a": "old"})
        manifest = self.path / "MANIFEST"
        original = manifest.read_bytes()
        manifest.write_text('{"generation":999}')
        before = files(self.path)
        for action in (s.begin, s.begin, s.compact, s.begin):
            with self.assertRaises(Corruption):
                action()
            self.assertEqual(files(self.path), before)
        manifest.write_bytes(original)
        self.assertEqual(s.begin().get("a"), "old")

    def test_manifest_inode_replacement_with_preserved_timestamp(self):
        s = self.store()
        self.write(s, {"a": "old"})
        old = s.begin()
        self.assertEqual(old.get("a"), "old")
        manifest = self.path / "MANIFEST"
        stat = manifest.stat()
        result = self.child('import sys; from cairn import Store; '
                            's=Store(sys.argv[1]); t=s.begin(); t.put("a","new"); '
                            't.commit(); s.compact(); s.close()')
        self.assertEqual(result.returncode, 0, result.stderr)
        generation = json.loads(manifest.read_text())["generation"]
        payload = json.dumps({"generation": generation}, separators=(",", ":")).encode()
        self.assertLessEqual(len(payload), stat.st_size)
        replacement = self.path / "manifest-replacement"
        replacement.write_bytes(payload + b" "*(stat.st_size-len(payload)))
        os.utime(replacement, ns=(stat.st_atime_ns, stat.st_mtime_ns))
        os.replace(replacement, manifest)
        self.assertNotEqual(manifest.stat().st_ino, stat.st_ino)
        fresh = s.begin()
        self.assertEqual(fresh.snapshot, 2)
        self.assertEqual(fresh.get("a"), "new")
        self.assertEqual(old.get("a"), "old")
        fresh.rollback()
        old.rollback()


def main():
    global PACKAGE_ROOT, Store, Conflict, Corruption, Closed
    parser = argparse.ArgumentParser()
    parser.add_argument("--package-root", type=Path, default=Path("/app"))
    parser.add_argument("--json-output", type=Path)
    parser.add_argument("--functional-only", action="store_true")
    args = parser.parse_args()
    PACKAGE_ROOT = args.package_root.resolve()
    sys.path.insert(0, str(PACKAGE_ROOT))
    from cairn import Store, Conflict, Corruption, Closed
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(CairnTests)
    if args.functional_only:
        suite = unittest.TestSuite(t for t in suite if "test_scale_" not in t.id())
    started = time.monotonic()
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    details = {"tests": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
               "passed": result.wasSuccessful(), "seconds": round(time.monotonic()-started, 3),
               "scale_results": SCALE_RESULTS,
               "failure_details": [{"test": str(t), "traceback": msg}
                                   for t, msg in result.failures + result.errors]}
    if args.json_output:
        args.json_output.write_text(json.dumps(details, indent=2) + "\n")
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
