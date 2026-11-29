import fcntl
import weakref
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
        self._cached_state = None
        self._cached_manifest_meta = None
        self._cached_wal_meta = None
        self._cached_wal_offset = 0
        self._active_txns = weakref.WeakSet()
        self._prune_counter = 0
        with self._locked():
            journal.initialize(self.path)
            self._refresh_locked()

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

    def _refresh_locked(self):
        state, man_meta, wal_meta, offset = journal.refresh(
            self.path,
            self._cached_state,
            self._cached_manifest_meta,
            self._cached_wal_meta,
            self._cached_wal_offset,
        )
        self._cached_state = state
        self._cached_manifest_meta = man_meta
        self._cached_wal_meta = wal_meta
        self._cached_wal_offset = offset

        self._prune_counter += 1
        if self._prune_counter % 16 == 0:
            active_snaps = [t.snapshot for t in self._active_txns if not t._closed]
            state.prune(active_snaps)

        return state

    def begin(self):
        with self._locked():
            state = self._refresh_locked()
            seq = state.seq
        t = Transaction(self, seq, state)
        self._active_txns.add(t)
        return t

    def _commit(self, transaction):
        with self._locked():
            state = self._refresh_locked()
            state.check_conflicts(
                transaction.snapshot,
                transaction._reads,
                transaction._writes,
                transaction._ranges,
            )
            next_seq = state.seq + 1
            journal.append(self.path, state.generation, next_seq, transaction._writes)
            self._refresh_locked()
            return next_seq

    def compact(self):
        with self._locked():
            state = self._refresh_locked()
            journal.compact(self.path, state)
            self._cached_state = None
            self._refresh_locked()

    def close(self):
        self._closed = True
