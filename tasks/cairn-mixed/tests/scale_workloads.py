"""Public, reproducible scale workloads. The verifier uses a pristine copy.

Linux uses /proc/self/io rchar: read bytes count even when the page cache is warm.
The portable fallback is for local development and is not the grading meter.
"""
import argparse
import builtins
import gc
import io
import json
import os
import random
import signal
import struct
import sys
import tempfile
import time
import tracemalloc
import zlib
from pathlib import Path

MIB = 1024 * 1024
LIMITS = {
    "snapshots": {"heap": 96*MIB, "reads": 128*MIB, "cpu": 12.0},
    "journal": {"heap": 64*MIB, "reads": 48*MIB, "cpu": 6.0},
    "scans": {"heap": 64*MIB, "reads": 16*MIB, "cpu": 10.0},
    "predicates": {"heap": 64*MIB, "reads": 16*MIB, "cpu": 12.0},
    "reclamation": {"heap": 64*MIB, "reads": 128*MIB, "cpu": 12.0},
    "wide_snapshots": {"heap": 160*MIB, "reads": 256*MIB, "cpu": 20.0},
    "deep_predicates": {"heap": 96*MIB, "reads": 32*MIB, "cpu": 20.0},
    "straddled_ranges": {"heap": 128*MIB, "reads": 48*MIB, "cpu": 20.0},
    "sparse_visibility": {"heap": 96*MIB, "reads": 32*MIB, "cpu": 15.0},
    "buffered_scans": {"heap": 96*MIB, "reads": 32*MIB, "cpu": 15.0},
}


class BudgetExceeded(Exception):
    pass


def frame(obj):
    payload = json.dumps(obj, ensure_ascii=True, separators=(",", ":")).encode()
    assert 1 <= len(payload) <= 8388608
    return struct.pack(">II", len(payload), zlib.crc32(payload)) + payload


def fixture(path, count, wal_records=0):
    path.mkdir()
    entries = [[f"key/{i:06d}", 1, f"value/{i:06d}/" + "x"*24] for i in range(count)]
    (path / "snapshot.0").write_bytes(frame({"sequence": 1, "entries": entries}))
    with (path / "wal.0").open("wb") as out:
        for i in range(wal_records):
            out.write(frame({"sequence": i+2, "writes": [[f"log/{i%512:04d}",
                                                       f"record/{i}/" + "q"*240]]}))
    (path / "MANIFEST").write_text('{"generation":0}')


class CountedFile:
    def __init__(self, inner, meter):
        self.inner, self.meter = inner, meter

    def _count(self, result):
        self.meter.bytes += len(result.encode() if isinstance(result, str) else result)
        return result

    def read(self, *args):
        return self._count(self.inner.read(*args))

    def readline(self, *args):
        return self._count(self.inner.readline(*args))

    def readlines(self, *args):
        return [self._count(line) for line in self.inner.readlines(*args)]

    def readinto(self, *args):
        size = self.inner.readinto(*args)
        self.meter.bytes += size or 0
        return size

    def __iter__(self):
        return self

    def __next__(self):
        result = self.readline()
        if not result:
            raise StopIteration
        return result

    def __enter__(self):
        self.inner.__enter__()
        return self

    def __exit__(self, *args):
        return self.inner.__exit__(*args)

    def __getattr__(self, name):
        return getattr(self.inner, name)


class PortableReads:
    """Development-only proxy on platforms without procfs."""
    def __init__(self, path):
        self.path = Path(os.path.abspath(path))
        self.prefix = str(self.path) + os.sep
        self.bytes = 0
        self.originals = []

    def start(self):
        for module, name in ((builtins, "open"), (io, "open")):
            original = getattr(module, name)
            self.originals.append((module, name, original))

            def wrapped(file, *args, _original=original, **kwargs):
                result = _original(file, *args, **kwargs)
                try:
                    matches = not isinstance(file, int) and os.path.abspath(os.fspath(file)).startswith(self.prefix)
                except (TypeError, OSError):
                    matches = False
                return CountedFile(result, self) if matches else result

            setattr(module, name, wrapped)

    def close(self):
        for module, name, original in self.originals:
            setattr(module, name, original)


def rchar():
    for line in Path("/proc/self/io").read_text().splitlines():
        if line.startswith("rchar:"):
            return int(line.split()[1])
    raise RuntimeError("procfs has no rchar counter")


class Meter:
    def __init__(self, scenario, path):
        self.scenario = scenario
        self.limits = LIMITS[scenario]
        self.portable = None
        if Path("/proc/self/io").exists():
            self.kind = "linux-rchar"
            self.initial_reads = rchar()
        else:
            self.kind = "portable-development-proxy"
            self.portable = PortableReads(path)
            self.portable.start()
            self.initial_reads = 0
        gc.collect()
        tracemalloc.start()
        self.start_cpu = time.process_time()
        self.last = {}
        self.previous_signal = None
        if hasattr(signal, "ITIMER_PROF"):
            self.previous_signal = signal.signal(signal.SIGPROF, self._cpu_alarm)
            signal.setitimer(signal.ITIMER_PROF, self.limits["cpu"] + 0.2)

    def _cpu_alarm(self, signum, current_frame):
        elapsed = time.process_time()-self.start_cpu
        if elapsed > self.limits["cpu"]:
            raise BudgetExceeded(f"CPU budget exceeded inside operation: {elapsed:.3f} > {self.limits['cpu']}")
        signal.setitimer(signal.ITIMER_PROF, max(0.05, self.limits["cpu"]-elapsed+0.1))

    def sample(self):
        reads = self.portable.bytes if self.portable else rchar()-self.initial_reads
        _, peak = tracemalloc.get_traced_memory()
        cpu = time.process_time()-self.start_cpu
        self.last = {"cpu_seconds": round(cpu, 6), "peak_heap_bytes": peak,
                     "read_bytes": reads, "read_meter": self.kind}
        return self.last

    def check(self):
        values = self.sample()
        if values["peak_heap_bytes"] > self.limits["heap"]:
            raise BudgetExceeded(f"Python heap budget exceeded: {values['peak_heap_bytes']} > {self.limits['heap']}")
        if values["read_bytes"] > self.limits["reads"]:
            raise BudgetExceeded(f"read amplification budget exceeded: {values['read_bytes']} > {self.limits['reads']}")
        if values["cpu_seconds"] > self.limits["cpu"]:
            raise BudgetExceeded(f"CPU budget exceeded: {values['cpu_seconds']} > {self.limits['cpu']}")

    def close(self):
        if self.previous_signal is not None:
            signal.setitimer(signal.ITIMER_PROF, 0)
            signal.signal(signal.SIGPROF, self.previous_signal)
        self.sample()
        tracemalloc.stop()
        if self.portable:
            self.portable.close()


def read_all(s):
    t = s.begin()
    result = t.scan()
    t.rollback()
    return result


def snapshots(path, seed, start_meter):
    fixture(path, 32768)
    from cairn import Store
    reader, writer = Store(path), Store(path)
    meter = start_meter()
    rng = random.Random(seed)
    held = []
    history = {}
    try:
        for i in range(384):
            t = reader.begin()
            key = f"hot/{rng.randrange(128):04d}"
            held.append((t, key, history.get(key)))
            assert t.get(key) == history.get(key)
            u = writer.begin()
            key = f"hot/{rng.randrange(128):04d}"
            value = f"update/{i}/{seed}"
            if i % 9 == 0:
                u.delete(key)
                value = None
            else:
                u.put(key, value)
            assert u.commit() == i+2
            history[key] = value
            if i % 48 == 47:
                writer.compact()
            if i % 8 == 0:
                for old, old_key, expected in rng.sample(held, min(4, len(held))):
                    assert old.get(old_key) == expected, "pinned snapshot observed later state"
                meter.check()
        for old, key, expected in held:
            assert old.get(key) == expected
            assert old.get("key/000123") == "value/000123/" + "x"*24
            old.rollback()
        # An old generation must not be used by a handle that survived compaction.
        current = reader.begin()
        for key, expected in history.items():
            assert current.get(key) == expected
        assert current.scan("hot/", "hot0") == sorted((k, v) for k, v in history.items() if v is not None)
        assert current.snapshot == writer.begin().snapshot == 385
        current.rollback()
        meter.check()
    finally:
        reader.close()
        writer.close()


def journal(path, seed, start_meter):
    fixture(path, 512, wal_records=12000)
    from cairn import Store
    reader, writer = Store(path), Store(path)
    meter = start_meter()
    rng = random.Random(seed)
    try:
        seq = 12001
        for i in range(256):
            for j in range(2):
                t = writer.begin()
                t.put(f"tail/{j}", f"{seed}/{i}/{j}")
                assert t.commit() == seq+1
                seq += 1
            t = reader.begin()
            assert t.snapshot == seq
            assert t.get("tail/0") == f"{seed}/{i}/0"
            assert t.get("tail/1") == f"{seed}/{i}/1"
            key = f"key/{rng.randrange(512):06d}"
            assert t.get(key) == f"value/{int(key[4:]):06d}/" + "x"*24
            t.rollback()
            if i % 64 == 63:
                # A process that died before completing a header leaves this tail.
                import fcntl
                with (path / "LOCK").open("a+b") as lock:
                    fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
                    with (path / "wal.0").open("ab") as out:
                        out.write(b"\0\0\0")
                        out.flush()
                        os.fsync(out.fileno())
                t = reader.begin()
                assert t.snapshot == seq
                t.rollback()
            if i % 8 == 0:
                meter.check()
        meter.check()
    finally:
        reader.close()
        writer.close()


def scans(path, seed, start_meter):
    fixture(path, 65536)
    from cairn import Store
    s = Store(path)
    meter = start_meter()
    rng = random.Random(seed)
    try:
        for i in range(6000):
            number = rng.randrange(65534)
            key = f"key/{number:06d}"
            t = s.begin()
            expected = [(f"key/{n:06d}", f"value/{n:06d}/" + "x"*24) for n in (number, number+1)]
            assert t.scan(key, None, limit=2) == expected
            assert t.scan(key, key, limit=1) == []
            assert t.scan(key, None, limit=0) == []
            assert t.commit() == 1
            if i % 16 == 0:
                meter.check()
        meter.check()
    finally:
        s.close()


def predicates(path, seed, start_meter):
    fixture(path, 65536)
    from cairn import Conflict, Store
    a, b = Store(path), Store(path)
    meter = start_meter()
    rng = random.Random(seed)
    seq = 1
    try:
        for i in range(1536):
            t = a.begin()
            lower = rng.randrange(16384, 49152)
            upper = lower + rng.randrange(1, 32)
            lo, hi = f"key/{lower:06d}", f"key/{upper:06d}"
            assert t.scan(lo, hi, limit=0) == []
            u = b.begin()
            # Most concurrent changes lie outside the predicate. Some are
            # tombstones inside it, which must conflict even with limit zero.
            inside = i % 7 == 0
            key = f"key/{lower:06d}" if inside else f"outside/{i%128:04d}"
            u.delete(key) if i % 3 == 0 else u.put(key, str(i))
            assert u.commit() == seq+1
            seq += 1
            t.put(f"receipt/{i:04d}", str(seed))
            if inside:
                try:
                    t.commit()
                except Conflict:
                    pass
                else:
                    raise AssertionError("missed predicate conflict")
            else:
                assert t.commit() == seq+1
                seq += 1
            if i % 16 == 0:
                meter.check()
        meter.check()
    finally:
        a.close()
        b.close()


def reclamation(path, seed, start_meter):
    fixture(path, 4096)
    from cairn import Store
    import fcntl
    s = Store(path)
    oldest = s.begin()
    meter = start_meter()
    rng = random.Random(seed)
    held, expected = [], {}
    seq = 1
    try:
        for batch in range(96):
            records = []
            for step in range(64):
                writes = []
                for number in sorted(rng.sample(range(64), 4)):
                    key = f"key/{number:06d}"
                    value = f"{seed}/{batch}/{step}/{number}/" + "v"*4096
                    expected[key] = value
                    writes.append([key, value])
                seq += 1
                records.append(frame({"sequence": seq, "writes": writes}))
            with (path / "LOCK").open("a+b") as lock:
                fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
                with (path / "wal.0").open("ab") as out:
                    out.write(b"".join(records))
                    out.flush()
                    os.fsync(out.fileno())
            t = s.begin()
            assert t.snapshot == seq
            for key, value in expected.items():
                assert t.get(key) == value
            key = f"key/{rng.randrange(64):06d}"
            held.append((t, key, expected[key]))
            if len(held) > 16:
                old, _, _ = held.pop(0)
                old.rollback()
            for old, key, value in held:
                assert old.get(key) == value
            assert oldest.get("key/000001") == "value/000001/" + "x"*24
            if batch % 8 == 0:
                gc.collect()
                meter.check()
        s.compact()
        assert oldest.get("key/000001") == "value/000001/" + "x"*24
        for t, key, value in held:
            assert t.get(key) == value
            t.rollback()
        oldest.rollback()
        gc.collect()
        meter.check()
    finally:
        s.close()


def wide_snapshots(path, seed, start_meter):
    fixture(path, 65536)
    from cairn import Store
    reader, writer = Store(path), Store(path)
    meter = start_meter()
    rng = random.Random(seed)
    held, history = [], {}
    try:
        for i in range(2048):
            number = 20000 + rng.randrange(8192)
            key = f"key/{number:06d}"
            expected = history.get(key, f"value/{number:06d}/" + "x"*24)
            t = reader.begin()
            assert t.snapshot == i+1
            assert t.get(key) == expected
            held.append((t, key, expected))
            u = writer.begin()
            value = None if i % 11 == 0 else f"wide/{seed}/{i}"
            u.delete(key) if value is None else u.put(key, value)
            assert u.commit() == i+2
            history[key] = value
            if i % 256 == 255:
                writer.compact()
            if i % 8 == 0:
                for old, old_key, old_value in rng.sample(held, min(4, len(held))):
                    assert old.get(old_key) == old_value
                    assert old.scan(old_key, old_key+"\0", 1) == ([] if old_value is None else [(old_key, old_value)])
                meter.check()
        for old, key, value in held:
            assert old.get(key) == value
            assert old.scan(key, key+"\0", 1) == ([] if value is None else [(key, value)])
            old.rollback()
        current = reader.begin()
        assert current.snapshot == 2049
        for key, value in history.items():
            assert current.get(key) == value
        current.rollback()
        gc.collect()
        meter.check()
    finally:
        reader.close()
        writer.close()


def deep_predicates(path, seed, start_meter):
    fixture(path, 65536)
    from cairn import Conflict, Store
    import fcntl
    s = Store(path)
    meter = start_meter()
    held = []
    try:
        for i in range(2048):
            t = s.begin()
            assert t.snapshot == 1
            # Long-lived read predicates cover unchanged base data. Independent
            # writes and derived receipts live outside this range.
            assert t.scan("key/", "key0", 0) == []
            t.put(f"receipt/{i:06d}", str(seed))
            held.append(t)
            if i % 8 == 0:
                meter.check()
        records = [frame({"sequence": i+2, "writes": [["outside/hot", f"{seed}/{i}"]]})
                   for i in range(8192)]
        with (path / "LOCK").open("a+b") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            with (path / "wal.0").open("ab") as out:
                out.write(b"".join(records))
                out.flush()
                os.fsync(out.fileno())
        del records
        for i, t in enumerate(held):
            assert t.commit() == 8194+i, "unrelated changes caused rejection or lost a sequence"
            if i % 8 == 0:
                meter.check()
        # The same old predicate must reject a genuinely relevant update too.
        stale = s.begin()
        stale.scan("key/", "key0", 0)
        fresh = s.begin()
        fresh.delete("key/012345")
        fresh.commit()
        stale.put("summary", "stale")
        try:
            stale.commit()
        except Conflict:
            pass
        else:
            raise AssertionError("missed relevant predicate change")
        s.compact()
        meter.check()
    finally:
        s.close()


def straddled_ranges(path, seed, start_meter):
    rng = random.Random(seed)
    prefix = rng.choice(["tenant/", "jobs/", "shared/", "雪/", "scope\0/"])
    path.mkdir()
    entries = [[f"{prefix}{i:06d}", 1, f"base/{i}"] for i in range(65536)]
    (path / "snapshot.0").write_bytes(frame({"sequence": 1, "entries": entries}))
    (path / "wal.0").write_bytes(b"")
    (path / "MANIFEST").write_text('{"generation":0}')
    del entries
    from cairn import Conflict, Store
    import fcntl
    s = Store(path)
    meter = start_meter()
    held = []
    try:
        for i in range(4096):
            lo = rng.randrange(16384, 24576)
            hi = rng.randrange(40960, 49152)
            t = s.begin()
            assert t.scan(f"{prefix}{lo:06d}", f"{prefix}{hi:06d}", 0) == []
            t.put(f"receipt/{i:06d}", str(seed))
            held.append(t)
            if i % 16 == 0:
                meter.check()
        records = []
        for i in range(32768):
            # Each commit's key envelope overlaps every read predicate, but
            # neither actual modified key belongs to any read predicate.
            writes = [[f"{prefix}{i%8192:06d}", str(i)],
                      [f"{prefix}{57344+i%8192:06d}", str(seed)]]
            records.append(frame({"sequence": i+2, "writes": writes}))
        with (path / "LOCK").open("a+b") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            with (path / "wal.0").open("ab") as out:
                out.write(b"".join(records))
                out.flush()
                os.fsync(out.fileno())
        del records
        for i, t in enumerate(held):
            assert t.commit() == 32770+i
            if i % 16 == 0:
                meter.check()
        stale = s.begin()
        stale.scan(f"{prefix}020000", f"{prefix}020100", 0)
        writer = s.begin()
        writer.delete(f"{prefix}020050")
        writer.commit()
        stale.put("summary", "invalid")
        try:
            stale.commit()
        except Conflict:
            pass
        else:
            raise AssertionError("missed relevant update")
        meter.check()
    finally:
        s.close()


def sparse_visibility(path, seed, start_meter):
    path.mkdir()
    count = 65536
    live = {f"key/{i:06d}": f"initial/{i}" for i in range(count-16, count)}
    entries = [[f"key/{i:06d}", 1, live.get(f"key/{i:06d}")] for i in range(count)]
    (path / "snapshot.0").write_bytes(frame({"sequence": 1, "entries": entries}))
    (path / "wal.0").write_bytes(b"")
    (path / "MANIFEST").write_text('{"generation":0}')
    del entries
    from cairn import Store
    s = Store(path)
    meter = start_meter()
    rng = random.Random(seed)
    held = []
    try:
        for i in range(4096):
            start = f"key/{rng.randrange(2048):06d}"
            t = s.begin()
            expected = sorted((k, v) for k, v in live.items() if k >= start)[:2]
            assert t.scan(start, None, 2) == expected
            if i % 256 == 0:
                held.append((t, start, expected))
                remove = rng.choice(sorted(live))
                insert = f"key/{4096+rng.randrange(8192):06d}"
                u = s.begin()
                u.delete(remove)
                u.put(insert, f"new/{seed}/{i}")
                u.commit()
                live.pop(remove)
                live[insert] = f"new/{seed}/{i}"
            else:
                t.rollback()
            if i % 16 == 0:
                for old, lower, old_expected in held[-3:]:
                    assert old.scan(lower, None, 2) == old_expected
                meter.check()
        s.compact()
        for old, lower, expected in held:
            assert old.scan(lower, None, 2) == expected
            old.rollback()
        t = s.begin()
        assert t.scan() == sorted(live.items())
        t.rollback()
        meter.check()
    finally:
        s.close()


def buffered_scans(path, seed, start_meter):
    fixture(path, 65536)
    from cairn import Store
    s = Store(path)
    meter = start_meter()
    rng = random.Random(seed)
    try:
        for i in range(4096):
            number = rng.randrange(32768)
            first, second = f"key/{number:06d}", f"key/{number+1:06d}"
            t = s.begin()
            t.delete(first)
            t.put(second, f"own/{seed}/{i}")
            t.put(first+"\0", "inserted")
            expected = [(first+"\0", "inserted"), (second, f"own/{seed}/{i}")]
            assert t.scan(first, None, 2) == expected
            assert t.get(first) is None
            t.rollback()
            if i % 16 == 0:
                meter.check()
        meter.check()
    finally:
        s.close()


SCENARIOS = {name: globals()[name] for name in LIMITS}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", choices=SCENARIOS, required=True)
    parser.add_argument("--seed", type=int, default=2027)
    parser.add_argument("--package-root", type=Path, default=Path("/app"))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    def embedded_only(event, args):
        if event in {"subprocess.Popen", "os.fork", "os.forkpty", "os.posix_spawn", "os.system"}:
            raise RuntimeError("Cairn must remain embedded; implementation helper processes are not allowed")
    sys.addaudithook(embedded_only)
    sys.path.insert(0, str(args.package_root.resolve()))
    report = {"scenario": args.scenario, "seed": args.seed, "passed": False,
              "limits": LIMITS[args.scenario]}
    meter = None
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="cairn-scale-") as temporary:
        path = Path(temporary) / "db"

        def start_meter():
            nonlocal meter
            meter = Meter(args.scenario, path)
            return meter

        try:
            SCENARIOS[args.scenario](path, args.seed, start_meter)
            report["passed"] = True
        except Exception as exc:
            report["error_type"] = type(exc).__name__
            report["error"] = str(exc)
        finally:
            if meter:
                meter.close()
                report.update(meter.last)
    report["wall_seconds"] = round(time.monotonic()-started, 6)
    encoded = json.dumps(report, indent=2)
    if args.output:
        args.output.write_text(encoded + "\n")
    print(encoded)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
