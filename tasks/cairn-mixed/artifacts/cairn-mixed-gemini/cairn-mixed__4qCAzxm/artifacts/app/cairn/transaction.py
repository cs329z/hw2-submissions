from .errors import Closed, Conflict


class Transaction:
    def __init__(self, store, snapshot, state):
        self._store = store
        self.snapshot = snapshot
        self._state = state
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
        return self._state.get_at_seq(key, self.snapshot)[1]

    def put(self, key, value):
        self._check()
        self._writes[key] = value

    def delete(self, key):
        self._check()
        self._writes[key] = None

    def scan(self, start="", stop=None, limit=None):
        self._check()
        self._ranges.append((start, stop))
        return self._state.scan_at_seq(
            self.snapshot,
            self._writes,
            start=start,
            stop=stop,
            limit=limit,
        )

    def commit(self):
        self._check()
        try:
            if not self._writes:
                return self.snapshot
            return self._store._commit(self)
        finally:
            self._closed = True

    def rollback(self):
        self._check()
        self._writes.clear()
        self._closed = True
