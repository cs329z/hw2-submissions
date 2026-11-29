import copy
import json
from .storage import connect
from .replay import apply


class Ledger:
    def __init__(self, path):
        self.db = connect(path)
        self.accounts = {}
        self.applied = set()
        self.pending = set()

    def ingest(self, batch_id, events):
        payload = json.dumps(events)
        old = self.db.execute('SELECT payload FROM batches WHERE id=?', (batch_id,)).fetchone()
        if old:
            if old[0] != payload:
                raise ValueError('batch mismatch')
            return self.snapshot()
        for event in events:
            if apply(self.accounts, event):
                self.applied.add(event['id'])
            else:
                self.pending.add(event['id'])
        self.db.execute('INSERT INTO batches VALUES (?, ?)', (batch_id, payload))
        self.db.commit()
        return self.snapshot()

    def snapshot(self):
        return copy.deepcopy({'accounts': dict(sorted(self.accounts.items())),
                              'applied': sorted(self.applied), 'pending': sorted(self.pending)})

    def close(self):
        self.db.close()
