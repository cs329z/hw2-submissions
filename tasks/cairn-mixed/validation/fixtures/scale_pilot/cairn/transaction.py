from .errors import Closed, Conflict


class Transaction:
    def __init__(self, store, snapshot):
        self._store = store
        self.snapshot = snapshot
        self._reads = set()
        self._ranges = []
        self._writes = {}
        self._closed = False

    def _check(self):
        self._store._check()
        if self._closed:
            raise Closed("transaction closed")

    def get(self, key):
        self._check()
        self._reads.add(key)
        if key in self._writes:
            return self._writes[key]
        return self._store._get_as_of(key, self.snapshot)

    def put(self, key, value):
        self._check()
        self._writes[key] = value

    def delete(self, key):
        self._check()
        self._writes[key] = None

    def scan(self, start="", stop=None, limit=None):
        self._check()
        if stop is not None and stop <= start:
            return []
        if limit is not None and limit < 0:
            return []
        self._ranges.append((start, stop))
        if limit == 0:
            return []
        return self._store._scan_as_of(self.snapshot, self._writes, start, stop, limit)

    def commit(self):
        self._check()
        try:
            if not self._writes:
                return self.snapshot
            return self._store._commit(self)
        finally:
            self._closed = True
            self._store._tx_closed(self)

    def rollback(self):
        self._check()
        try:
            self._writes.clear()
        finally:
            self._closed = True
            self._store._tx_closed(self)
