import bisect
import fcntl
from contextlib import contextmanager
from pathlib import Path

from . import journal
from .errors import Closed, Conflict
from .transaction import Transaction


class Store:
    def __init__(self, directory):
        self.path = Path(directory)
        self.path.mkdir(parents=True, exist_ok=True)
        self._closed = False
        self._journal = journal.JournalState(self.path)
        with self._locked():
            journal.initialize(self.path)
            self._journal.refresh()

    def _check(self):
        if self._closed:
            raise Closed("store closed")

    @contextmanager
    def _locked(self):
        self._check()
        # A fresh descriptor per operation avoids lock ownership shared by handles.
        with (self.path / "LOCK").open("a+b") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)

    def begin(self):
        with self._locked():
            self._journal.refresh()
            seq = self._journal.seq
            base_map = self._journal.base_map
            base_live_keys = self._journal.base_live_keys
            overlay = dict(self._journal.wal_overlay) if self._journal.wal_overlay else None
        return Transaction(self, seq, base_map, base_live_keys, overlay)

    def _commit(self, transaction):
        with self._locked():
            self._journal.refresh()
            j = self._journal

            # Check point conflicts
            watched = transaction._reads | transaction._writes.keys()
            for key in watched:
                entry = j.state.get(key)
                if entry is not None and entry[0] > transaction.snapshot:
                    raise Conflict(key)

            # Check range conflicts
            for start, stop in transaction._ranges:
                if stop is not None and stop <= start:
                    continue

                # If transaction snapshot is >= j.base_seq, check WAL modifications
                if transaction.snapshot >= j.base_seq:
                    idx = bisect.bisect_left(j.wal_keys_sorted, start)
                    while idx < len(j.wal_keys_sorted):
                        k = j.wal_keys_sorted[idx]
                        if stop is not None and k >= stop:
                            break
                        if j.wal_key_last_seq[k] > transaction.snapshot:
                            raise Conflict(k)
                        idx += 1
                else:
                    # Compaction happened since begin; check full state
                    idx = bisect.bisect_left(j.base_all_keys, start)
                    while idx < len(j.base_all_keys):
                        k = j.base_all_keys[idx]
                        if stop is not None and k >= stop:
                            break
                        if j.state[k][0] > transaction.snapshot:
                            raise Conflict(k)
                        idx += 1
                    # Also check any new keys in WAL
                    idx = bisect.bisect_left(j.wal_keys_sorted, start)
                    while idx < len(j.wal_keys_sorted):
                        k = j.wal_keys_sorted[idx]
                        if stop is not None and k >= stop:
                            break
                        if j.wal_key_last_seq[k] > transaction.snapshot:
                            raise Conflict(k)
                        idx += 1

            new_seq = j.seq + 1
            j.apply_own_commit(new_seq, transaction._writes)
            return new_seq

    def compact(self):
        with self._locked():
            self._journal.refresh()
            self._journal.apply_own_compact()

    def close(self):
        self._closed = True
