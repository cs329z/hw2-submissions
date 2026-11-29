"""Reference implementation: durable journal with deterministic full replay."""
import json
import sqlite3


def _positive(value):
    return type(value) is int and value > 0


def _text(value):
    return isinstance(value, str) and bool(value)


def _slots(event):
    if event['kind'] == 'deposit':
        return [(event['account'], event['seq'])]
    return [(event['source'], event['source_seq']), (event['target'], event['target_seq'])]


def _canonical(batch_id, events):
    if not _text(batch_id) or not isinstance(events, list):
        raise ValueError('invalid batch')
    unique = {}
    for event in events:
        if not isinstance(event, dict):
            raise ValueError('event must be a dict')
        kind = event.get('kind')
        if kind == 'deposit':
            fields = {'id', 'kind', 'account', 'seq', 'amount'}
            text_fields, int_fields = ('id', 'account'), ('seq', 'amount')
        elif kind == 'transfer':
            fields = {'id', 'kind', 'source', 'target', 'source_seq', 'target_seq', 'amount'}
            text_fields, int_fields = ('id', 'source', 'target'), ('source_seq', 'target_seq', 'amount')
        else:
            raise ValueError('unknown kind')
        if set(event) != fields or any(not _text(event[k]) for k in text_fields):
            raise ValueError('invalid fields')
        if any(not _positive(event[k]) for k in int_fields):
            raise ValueError('invalid integer')
        if kind == 'transfer' and event['source'] == event['target']:
            raise ValueError('self transfer')
        encoded = json.dumps(event, sort_keys=True, separators=(',', ':'))
        if event['id'] in unique and unique[event['id']] != encoded:
            raise ValueError('conflicting event ID within batch')
        unique[event['id']] = encoded
    return unique, json.dumps(sorted(unique.values()), separators=(',', ':'))


def _replay(events):
    accounts = {name: {'balance': 0, 'seq': 0}
                for event in events for name, _ in _slots(event)}
    pending = {e['id']: e for e in events}
    applied = []
    while True:
        selected = None
        for event_id in sorted(pending):
            event = pending[event_id]
            if not all(accounts[name]['seq'] + 1 == seq for name, seq in _slots(event)):
                continue
            if event['kind'] == 'transfer' and accounts[event['source']]['balance'] < event['amount']:
                continue
            selected = event
            break
        if selected is None:
            break
        if selected['kind'] == 'deposit':
            accounts[selected['account']]['balance'] += selected['amount']
        else:
            accounts[selected['source']]['balance'] -= selected['amount']
            accounts[selected['target']]['balance'] += selected['amount']
        for name, seq in _slots(selected):
            accounts[name]['seq'] = seq
        applied.append(selected['id'])
        del pending[selected['id']]
    return {'accounts': dict(sorted(accounts.items())), 'applied': sorted(applied), 'pending': sorted(pending)}


class Ledger:
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=10, isolation_level=None)
        try:
            self.db.execute('BEGIN IMMEDIATE')
            self.db.execute('CREATE TABLE IF NOT EXISTS events (id TEXT PRIMARY KEY, body TEXT NOT NULL)')
            self.db.execute('CREATE TABLE IF NOT EXISTS receipts (id TEXT PRIMARY KEY, body TEXT NOT NULL)')
            self.db.commit()
        except BaseException:
            self.db.rollback()
            self.db.close()
            raise

    def _events(self):
        return [json.loads(row[0]) for row in self.db.execute('SELECT body FROM events').fetchall()]

    def snapshot(self):
        # One SELECT gives one committed journal; replay never reads mutable DB state.
        return _replay(self._events())

    def ingest(self, batch_id, events):
        unique, fingerprint = _canonical(batch_id, events)
        try:
            self.db.execute('BEGIN IMMEDIATE')
            receipt = self.db.execute('SELECT body FROM receipts WHERE id=?', (batch_id,)).fetchone()
            if receipt is not None:
                if receipt[0] != fingerprint:
                    raise ValueError('conflicting batch retry')
                result = self.snapshot()
                self.db.commit()
                return result
            existing = self._events()
            by_id = {e['id']: e for e in existing}
            occupied = {slot: e['id'] for e in existing for slot in _slots(e)}
            for event_id, encoded in unique.items():
                event = json.loads(encoded)
                if event_id in by_id:
                    if by_id[event_id] != event:
                        raise ValueError('conflicting event ID')
                    continue
                for slot in _slots(event):
                    if slot in occupied and occupied[slot] != event_id:
                        raise ValueError('conflicting account sequence')
                    occupied[slot] = event_id
                self.db.execute('INSERT INTO events VALUES (?, ?)', (event_id, encoded))
                by_id[event_id] = event
            self.db.execute('INSERT INTO receipts VALUES (?, ?)', (batch_id, fingerprint))
            result = self.snapshot()
            self.db.commit()
            return result
        except BaseException:
            self.db.rollback()
            raise

    def close(self):
        self.db.close()
