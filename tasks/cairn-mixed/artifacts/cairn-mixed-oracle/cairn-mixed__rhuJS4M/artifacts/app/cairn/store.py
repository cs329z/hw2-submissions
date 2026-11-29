import fcntl
from contextlib import contextmanager
from pathlib import Path

from . import journal
from .errors import Closed, Conflict
from .reader import Reader
from .transaction import Transaction


class Store:
    def __init__(self, directory):
        self.path = Path(directory)
        self.path.mkdir(parents=True, exist_ok=True)
        self._closed = False
        self._reader = Reader(self.path)
        with self._locked():
            journal.initialize(self.path)
            self._reader.refresh()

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
            self._reader.refresh()
            return Transaction(self, self._reader.sequence, self._reader.index)

    def _commit(self, transaction):
        with self._locked():
            self._reader.refresh()
            reader = self._reader
            seq, state = reader.sequence, reader.index
            watched = transaction._reads | transaction._writes.keys()
            for key in watched:
                if state.get(key, (0, None))[0] > transaction.snapshot:
                    raise Conflict(key)
            for start, stop in transaction._ranges:
                if state.changed_in_range(start, stop, transaction.snapshot):
                    raise Conflict("predicate")
            frame_bytes = journal.append(self.path, reader.generation, seq + 1, transaction._writes)
            reader.committed(seq + 1, transaction._writes, frame_bytes)
            return seq + 1

    def compact(self):
        with self._locked():
            self._reader.refresh()
            reader = self._reader
            journal.compact(self.path, reader.generation, reader.sequence, reader.index)
            reader.compacted(reader.generation + 1)

    def close(self):
        self._closed = True
