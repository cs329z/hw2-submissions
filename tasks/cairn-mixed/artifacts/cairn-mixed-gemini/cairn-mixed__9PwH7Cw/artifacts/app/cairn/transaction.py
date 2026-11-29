from .errors import Closed


class Transaction:
    def __init__(self, store, state, snapshot):
        self._store = store
        self._state = state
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
        return self._state.get(key, self.snapshot)

    def put(self, key, value):
        self._check()
        self._writes[key] = value

    def delete(self, key):
        self._check()
        self._writes[key] = None

    def scan(self, start="", stop=None, limit=None):
        self._check()
        self._ranges.append((start, stop))
        if limit == 0 or (stop is not None and stop <= start):
            return []
        if not self._writes:
            return self._state.scan(start, stop, limit, self.snapshot)

        if stop == start + "\0":
            val = self.get(start)
            return [(start, val)] if val is not None else []

        fetch_limit = None if limit is None else limit + len(self._writes)
        base_items = self._state.scan(start, stop, fetch_limit, self.snapshot)

        merged = {k: v for k, v in base_items if k not in self._writes}
        for k, v in self._writes.items():
            if v is not None and k >= start and (stop is None or k < stop):
                merged[k] = v
        res = [(k, merged[k]) for k in sorted(merged.keys())]
        return res if limit is None else res[:limit]

    def commit(self):
        self._check()
        try:
            if not self._writes:
                return self.snapshot
            return self._store._commit(self)
        finally:
            self._close()

    def rollback(self):
        self._check()
        self._writes.clear()
        self._close()

    def _close(self):
        if not self._closed:
            self._closed = True
            self._store._unregister_transaction(self)

    def __del__(self):
        if not self._closed:
            try:
                self._close()
            except Exception:
                pass
