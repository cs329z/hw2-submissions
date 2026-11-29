"""Behavioral tests; expected projections use an independent in-memory fold."""
import copy
import json
import os
import random
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from reconcile import initialize, apply_batch, snapshot


def event(i, **changes):
    row = dict(event_id=f'e{i:04d}', sku='bolt', partition='p', offset=i,
               version=i, kind='add', quantity=1)
    row.update(changes)
    return row


def expected(events):
    unique = {e['event_id']: e for e in events}
    inventory, checkpoints = {}, {}
    for e in sorted(unique.values(), key=lambda e: (e['version'], e['event_id'])):
        s = e['sku']
        if e['kind'] == 'delete':
            inventory.pop(s, None)
        elif e['kind'] == 'set':
            inventory[s] = e['quantity']
        else:
            inventory[s] = inventory.get(s, 0) + e['quantity']
        p = e['partition']
        checkpoints[p] = max(checkpoints.get(p, -1), e['offset'])
    return dict(inventory=inventory, checkpoints=checkpoints)


def raw_state(conn):
    return {t: sorted(conn.execute(f'SELECT * FROM {t}').fetchall())
            for t in ('events', 'inventory', 'checkpoints')}


class Contract(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(':memory:')
        initialize(self.conn)

    def tearDown(self):
        self.conn.close()

    def test_empty_and_zero_presence(self):
        self.assertEqual(apply_batch(self.conn, iter(())), {'accepted': 0, 'duplicates': 0})
        self.assertEqual(snapshot(self.conn), expected([]))
        rows = [event(0, kind='set', quantity=0), event(1, sku='nut', kind='delete', quantity=None)]
        apply_batch(self.conn, rows)
        self.assertEqual(snapshot(self.conn), expected(rows))

    def test_late_events_and_tie_order(self):
        rows = [event(20, version=0, kind='set', quantity=20),
                event(2, version=1, kind='delete', quantity=None),
                event(3, version=1, kind='add', quantity=-4),
                event(1, version=0, kind='set', quantity=100)]
        for e in rows:
            apply_batch(self.conn, [e])
        self.assertEqual(snapshot(self.conn), expected(rows))

    def test_duplicates_and_no_input_mutation(self):
        row = event(1)
        original = copy.deepcopy(row)
        decorated = dict(reversed(list(row.items())))
        decorated['trace'] = {'ignored': True}
        self.assertEqual(apply_batch(self.conn, iter([row, decorated, row])),
                         {'accepted': 1, 'duplicates': 2})
        self.assertEqual(apply_batch(self.conn, [decorated]), {'accepted': 0, 'duplicates': 1})
        self.assertEqual(row, original)
        self.assertEqual(snapshot(self.conn), expected([row]))

    def test_every_identity_field_is_checked(self):
        base = event(5)
        apply_batch(self.conn, [base])
        before = raw_state(self.conn)
        for field, value in [('sku', 'other'), ('partition', 'q'), ('offset', 6),
                             ('version', 6), ('kind', 'set'), ('quantity', 0)]:
            with self.subTest(field=field):
                conflict = dict(base, **{field: value})
                with self.assertRaises(ValueError):
                    apply_batch(self.conn, [event(100), conflict])
                self.assertEqual(raw_state(self.conn), before)

    def test_stream_position_conflict(self):
        apply_batch(self.conn, [event(1)])
        before = raw_state(self.conn)
        with self.assertRaises(ValueError):
            apply_batch(self.conn, [event(4), event(2, offset=1)])
        self.assertEqual(raw_state(self.conn), before)
        self.assertEqual(apply_batch(self.conn, [event(2, partition='q', offset=1)])['accepted'], 1)

    def test_conflicts_within_batch(self):
        before = raw_state(self.conn)
        for rows in ([event(1), event(1, quantity=4)], [event(1), event(2, offset=1)]):
            with self.assertRaises(ValueError):
                apply_batch(self.conn, rows)
            self.assertEqual(raw_state(self.conn), before)

    def test_invalid_records_roll_back_all_tables(self):
        apply_batch(self.conn, [event(0)])
        before = raw_state(self.conn)
        invalid = [None, [], {}, event(1, kind='unknown'), event(1, quantity=True),
                   event(1, quantity=1.5), event(1, kind='delete', quantity=0),
                   event(1, kind='set', quantity=None), event(1, version=True),
                   event(1, offset=True), event(1, version=-1), event(1, offset=-1),
                   event(1, sku=''), event(1, partition=''), event(1, event_id=''),
                   event(1, sku=1), event(1, offset='1')]
        for field in event(1):
            row = event(1)
            del row[field]
            invalid.append(row)
        for bad in invalid:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    apply_batch(self.conn, [event(50), bad])
                self.assertEqual(raw_state(self.conn), before)
        apply_batch(self.conn, [event(2)])
        self.assertEqual(snapshot(self.conn), expected([event(0), event(2)]))

    def test_iterator_failure(self):
        failure = RuntimeError('upstream connection lost')
        def broken():
            yield event(1)
            raise failure
        before = raw_state(self.conn)
        with self.assertRaises(RuntimeError) as caught:
            apply_batch(self.conn, broken())
        self.assertIs(caught.exception, failure)
        self.assertEqual(raw_state(self.conn), before)
        apply_batch(self.conn, [event(2)])
        self.assertEqual(snapshot(self.conn), expected([event(2)]))

    def test_caller_owns_successful_transaction(self):
        c = self.conn
        c.execute('CREATE TABLE unrelated (value TEXT)')
        c.execute("INSERT INTO unrelated VALUES ('keep until rollback')")
        apply_batch(c, [event(1)])
        initialize(c)
        self.assertTrue(c.in_transaction)
        self.assertEqual(snapshot(c), expected([event(1)]))
        c.rollback()
        self.assertEqual(c.execute('SELECT * FROM unrelated').fetchall(), [])
        self.assertEqual(snapshot(c), expected([]))

    def test_failed_batch_preserves_caller_work(self):
        c = self.conn
        c.execute('CREATE TABLE unrelated (value TEXT)')
        c.execute("INSERT INTO unrelated VALUES ('keep')")
        with self.assertRaises(ValueError):
            apply_batch(c, [event(1), event(2, quantity=None)])
        self.assertTrue(c.in_transaction)
        self.assertEqual(c.execute('SELECT * FROM unrelated').fetchall(), [('keep',)])
        self.assertEqual(snapshot(c), expected([]))
        c.commit()

    def test_migrate_v1_and_reinitialize(self):
        # Independent frozen copy of the documented v1 schema.
        c = sqlite3.connect(':memory:')
        self.addCleanup(c.close)
        c.executescript('''CREATE TABLE events(event_id TEXT PRIMARY KEY, sku TEXT NOT NULL,
          partition TEXT NOT NULL, offset INTEGER NOT NULL, version INTEGER NOT NULL,
          kind TEXT NOT NULL, quantity INTEGER);
          CREATE TABLE inventory(sku TEXT PRIMARY KEY, quantity INTEGER NOT NULL);
          CREATE TABLE checkpoints(partition TEXT PRIMARY KEY, offset INTEGER NOT NULL);''')
        rows = [event(9, version=2, kind='add', quantity=3),
                event(2, version=1, kind='set', quantity=20)]
        c.executemany('INSERT INTO events VALUES (?,?,?,?,?,?,?)', [tuple(e.values()) for e in rows])
        c.execute("INSERT INTO inventory VALUES ('bolt', 999)")
        c.execute("INSERT INTO checkpoints VALUES ('p', 9)")
        c.commit()
        initialize(c)
        self.assertEqual(snapshot(c), expected(rows))
        before = raw_state(c)
        initialize(c)
        self.assertEqual(raw_state(c), before)
        self.assertEqual(apply_batch(c, [rows[0]])['duplicates'], 1)
        with self.assertRaises(ValueError):
            apply_batch(c, [event(80, offset=9)])
        self.assertEqual(raw_state(c), before)

    def test_file_persistence_and_new_process(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'inventory.sqlite')
            c = sqlite3.connect(path)
            initialize(c)
            rows = [event(9, quantity=12), event(1, kind='set', quantity=4)]
            apply_batch(c, rows)
            other = sqlite3.connect(path)
            self.assertEqual(snapshot(other), expected(rows))
            other.close()
            before = raw_state(c)
            snapshot(c)
            self.assertEqual(raw_state(c), before)
            c.close()
            code = ('import sqlite3,json,sys; from reconcile import initialize,apply_batch,snapshot; '
                    'c=sqlite3.connect(sys.argv[1]); initialize(c); '
                    'print(json.dumps([apply_batch(c,json.loads(sys.argv[2])),snapshot(c)]))')
            out = subprocess.check_output([sys.executable, '-c', code, path, json.dumps(rows)], text=True)
            self.assertEqual(json.loads(out), [{'accepted': 0, 'duplicates': 2}, expected(rows)])

    def test_seeded_replay_across_batch_boundaries(self):
        for seed in range(8):
            with self.subTest(seed=seed):
                rng = random.Random(seed)
                rows = []
                for i in range(100):
                    kind = rng.choice(['set', 'add', 'delete'])
                    rows.append(event(i, sku=rng.choice(['bolt', 'nut', 'washer', 'café']),
                                      partition=rng.choice(['east', 'west']), version=rng.randrange(12),
                                      kind=kind, quantity=None if kind == 'delete' else rng.randint(-20, 20)))
                arrivals = rows + rng.sample(rows, 40)
                rng.shuffle(arrivals)
                c = sqlite3.connect(':memory:')
                try:
                    initialize(c)
                    seen = []
                    ids = set()
                    for start in range(0, len(arrivals), 7):
                        batch = arrivals[start:start+7]
                        fresh = len({e['event_id'] for e in batch} - ids)
                        self.assertEqual(apply_batch(c, iter(batch)),
                                         {'accepted': fresh, 'duplicates': len(batch)-fresh})
                        seen.extend(batch)
                        ids.update(e['event_id'] for e in batch)
                        self.assertEqual(snapshot(c), expected(seen))
                    self.assertEqual(snapshot(c), expected(rows))
                finally:
                    c.close()


if __name__ == '__main__':
    unittest.main(verbosity=2)
