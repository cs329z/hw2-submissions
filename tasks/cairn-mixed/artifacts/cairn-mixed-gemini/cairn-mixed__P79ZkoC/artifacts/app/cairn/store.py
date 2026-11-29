from collections import defaultdict
from contextlib import contextmanager
import fcntl
from pathlib import Path

from . import journal
from .errors import Closed, Conflict
from .state import StoreState
from .transaction import Transaction

_REGISTRY = {}
_HANDLE_COUNTS = defaultdict(int)


class Store:
    def __init__(self, directory):
        self.path = Path(directory)
        self.path.mkdir(parents=True, exist_ok=True)
        self._resolved = str(self.path.resolve())
        self._closed = False
        with self._locked():
            if self._resolved not in _REGISTRY:
                state = StoreState(self.path)
                state.refresh()
                _REGISTRY[self._resolved] = state
            else:
                _REGISTRY[self._resolved].refresh()
        self._state = _REGISTRY[self._resolved]
        _HANDLE_COUNTS[self._resolved] += 1

    def _check(self):
        if self._closed:
            raise Closed("store closed")

    @contextmanager
    def _locked(self):
        self._check()
        with (self.path / "LOCK").open("a+b") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)

    def begin(self):
        with self._locked():
            self._state.refresh()
            seq = self._state.seq
        return Transaction(self, seq, self._state)

    def _commit(self, transaction):
        with self._locked():
            self._state.refresh()
            watched = transaction._reads | transaction._writes.keys()
            for key in watched:
                v = self._state.get_latest_version(key)
                if v > transaction.snapshot:
                    raise Conflict(key)

            for start, stop in transaction._ranges:
                if self._state.range_has_conflict(start, stop, transaction.snapshot):
                    key = self._state.find_conflicting_key_in_range(start, stop, transaction.snapshot)
                    raise Conflict(key)

            new_seq = self._state.seq + 1
            journal.append(self.path, self._state.generation, new_seq, transaction._writes)

            parsed_writes = sorted(transaction._writes.items())
            self._state.apply_writes(new_seq, parsed_writes)

            wal_file = self.path / f"wal.{self._state.generation}"
            w_stat = wal_file.stat()
            self._state.wal_stat = (w_stat.st_ino, w_stat.st_mtime_ns, w_stat.st_size)
            self._state.wal_offset = w_stat.st_size

            return new_seq

    def compact(self):
        with self._locked():
            self._state.refresh()
            journal.compact(self.path, self._state.generation, self._state.seq, self._state.items)
            self._state.refresh()
            self._state.prune_history()

    def close(self):
        if not self._closed:
            self._closed = True
            _HANDLE_COUNTS[self._resolved] -= 1
            if _HANDLE_COUNTS[self._resolved] <= 0:
                _REGISTRY.pop(self._resolved, None)
                _HANDLE_COUNTS.pop(self._resolved, None)
