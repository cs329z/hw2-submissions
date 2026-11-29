from .errors import Closed, Conflict


class Transaction:
    def __init__(self, store, snapshot):
        self._store = store
        self.snapshot = snapshot
        self._reads = None
        self._ranges = None
        self._writes = None
        self._closed = False

    def _check(self):
        self._store._check()
        if self._closed:
            raise Closed("transaction closed")

    def get(self, key):
        self._check()
        if self._reads is None:
            self._reads = set()
        self._reads.add(key)
        if self._writes is not None and key in self._writes:
            return self._writes[key]
        return self._store.get_at_snapshot(key, self.snapshot)

    def put(self, key, value):
        self._check()
        if self._writes is None:
            self._writes = {}
        self._writes[key] = value

    def delete(self, key):
        self._check()
        if self._writes is None:
            self._writes = {}
        self._writes[key] = None

    def scan(self, start="", stop=None, limit=None):
        self._check()
        if self._ranges is None:
            self._ranges = []
        self._ranges.append((start, stop))
        if stop is not None and stop <= start:
            return []
        if limit == 0:
            return []
        return self._store.scan_at_snapshot(start, stop, limit, self.snapshot, self._writes)

    def commit(self):
        self._check()
        try:
            if not self._writes:
                return self.snapshot
            return self._store._commit(self)
        finally:
            self._closed = True
            self._store._unregister_transaction(self)

    def rollback(self):
        self._check()
        if self._writes is not None:
            self._writes.clear()
        self._closed = True
        self._store._unregister_transaction(self)
