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
        with self._locked():
            journal.initialize(self.path)
            journal.load(self.path)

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
            _, seq, state = journal.load(self.path)
        return Transaction(self, seq, state)

    def _commit(self, transaction):
        with self._locked():
            generation, seq, state = journal.load(self.path)
            watched = transaction._reads | transaction._writes.keys()
            for key, (version, _) in state.items():
                in_range = any(key >= start and (stop is None or key < stop)
                               for start, stop in transaction._ranges)
                if version > transaction.snapshot and (key in watched or in_range):
                    raise Conflict(key)
            journal.append(self.path, generation, seq + 1, transaction._writes)
            return seq + 1

    def compact(self):
        with self._locked():
            generation, seq, state = journal.load(self.path)
            journal.compact(self.path, generation, seq, state)

    def close(self):
        self._closed = True
