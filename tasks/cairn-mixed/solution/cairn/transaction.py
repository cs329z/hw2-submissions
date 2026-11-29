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
        return self._state.get(key, (0, None))[1]

    def put(self, key, value):
        self._check()
        self._writes[key] = value

    def delete(self, key):
        self._check()
        self._writes[key] = None

    def scan(self, start="", stop=None, limit=None):
        self._check()
        self._ranges.append((start, stop))
        if limit == 0 or stop is not None and stop <= start:
            return []
        own = iter(sorted((key, value) for key, value in self._writes.items()
                          if key >= start and (stop is None or key < stop)))
        base = iter(self._state.range_items(start, stop, live_only=True))
        a, b = next(own, None), next(base, None)
        result = []
        while a is not None or b is not None:
            if a is not None and (b is None or a[0] <= b[0]):
                key, value = a
                a = next(own, None)
                if b is not None and b[0] == key:
                    b = next(base, None)
            else:
                key, (_, value) = b
                b = next(base, None)
            if value is not None:
                result.append((key, value))
                if limit is not None and len(result) >= limit:
                    break
        return result

    def commit(self):
        self._check()
        try:
            if not self._writes:
                return self.snapshot
            return self._store._commit(self)
        finally:
            self._closed = True
            self._state = None
            self._reads.clear()
            self._ranges.clear()
            self._writes.clear()

    def rollback(self):
        self._check()
        self._writes.clear()
        self._closed = True
        self._state = None
        self._reads.clear()
        self._ranges.clear()
