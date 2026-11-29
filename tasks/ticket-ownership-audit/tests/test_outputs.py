"""Check the public CLI using hand-computed, search-based, and analytic outcomes."""
import json
import os
import random
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from collections import defaultdict
from pathlib import Path

SCRIPT = Path(os.environ.get('AUDIT_SCRIPT', '/app/audit.py')).resolve()
SCHEMA = Path(__file__).with_name('schema.sql').read_text()


def by_search(accounts, revisions, tickets):
    """Compute each small answer from scratch by exploring active links."""
    owners = dict(accounts)
    result = []
    for ticket, root, time, cutoff, dispute in sorted(tickets):
        chosen = {}
        for claim, recorded, *fields in sorted(revisions, key=lambda row: row[1]):
            if recorded <= cutoff:
                chosen[claim] = fields
        edges = []
        for account, email, lo, hi in chosen.values():
            if account is None or time < lo or (hi is not None and time >= hi):
                continue
            key = email.strip().casefold()
            if dispute is None or key != dispute.strip().casefold():
                edges.append((account, key))

        def reachable(omit):
            graph = defaultdict(set)
            for i, (a, b) in enumerate(edges):
                if i != omit:
                    graph[a].add(b)
                    graph[b].add(a)
            todo, seen = [root], {root}
            while todo:
                neighbors = graph[todo.pop()] - seen
                todo.extend(neighbors)
                seen.update(neighbors)
            return {owners[v] for v in seen if owners.get(v) is not None}

        full = reachable(None)
        losses = {owner:0 for owner in full}
        for i in range(len(edges)):
            for owner in full - reachable(i):
                losses[owner] += 1
        result.append([ticket, sorted([owner, n] for owner, n in losses.items())])
    return result


class AuditTests(unittest.TestCase):
    def check(self, accounts, revisions, tickets, expected):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'archive.sqlite'
            with sqlite3.connect(path) as db:
                db.executescript(SCHEMA)
                db.executemany('INSERT INTO accounts VALUES (?,?)', accounts)
                db.executemany('INSERT INTO revisions VALUES (?,?,?,?,?,?)', revisions)
                db.executemany('INSERT INTO tickets VALUES (?,?,?,?,?)', tickets)
            before = path.read_bytes()
            run = subprocess.run([sys.executable, SCRIPT, path], cwd=directory, text=True,
                                 capture_output=True, timeout=50)
            self.assertEqual(run.returncode, 0, run.stderr[-1200:])
            if before != path.read_bytes():
                # Physical layout can change without changing the input data.
                with sqlite3.connect(":memory:") as original, sqlite3.connect(path) as final:
                    original.deserialize(before)
                    schema_query = "SELECT type, name, tbl_name, sql FROM sqlite_master ORDER BY name"
                    self.assertEqual(original.execute(schema_query).fetchall(),
                                     final.execute(schema_query).fetchall())
                    for table, order in [('accounts', 'id'), ('revisions', 'claim, recorded'),
                                         ('tickets', 'id')]:
                        query = f'SELECT * FROM {table} ORDER BY {order}'
                        self.assertEqual(original.execute(query).fetchall(),
                                         final.execute(query).fetchall())
            lines = run.stdout.splitlines()
            self.assertEqual(len(lines), len(expected))
            for line, want in zip(lines, expected):
                got = json.loads(line)
                self.assertIs(type(got[0]), int)
                self.assertEqual(got, want, f'ticket {want[0]}')
                for _, count in got[1]:
                    self.assertIs(type(count), int, f'ticket {want[0]} claim count')

    def test_empty(self):
        self.check([], [], [], [])

    def test_replaced_evidence_and_local_disputes(self):
        accounts = [(17, 'North'), (-4, None), (18, 'South'), (3, 'North')]
        revisions = [(1, 3, 17, 'straße', 0, None), (2, 1, -4, ' STRASSE ', 0, None),
                     (3, 1, -4, 'loop', 4, 10), (4, 1, 18, 'loop', 0, None),
                     (3, 2, -4, 'loop', 4, 7), (3, 4, None, None, None, None),
                     (3, 7, 3, 'new', 0, None), (5, 1, -4, 'NEW', 0, None)]
        tickets = [(25, -4, 7, 1, None), (30, -4, 7, 3, None), (31, -4, 6, 3, 'strasse'),
                   (40, -4, 6, 4, 'straße'), (41, -4, 6, 7, 'straße'), (42, -4, 7, 0, None)]
        self.check(accounts, revisions[::-1], tickets[::-1],
                   [[25, [['South', 2]]], [30, [['North', 2]]], [31, [['South', 2]]], [40, []],
                    [41, [['North', 2]]], [42, []]])

    def test_shared_label_and_parallel_evidence(self):
        accounts = [(1, None), (2, None), (3, 'Org'), (4, 'Org'), (5, 'Other')]
        # The two routes to Org diverge at account 2. Only the shared prefix
        # counts. The duplicated record independently supports half the prefix.
        edges = [(1, 'prefix'), (1, 'prefix'), (2, 'prefix'), (2, 'left'), (3, 'left'),
                 (2, 'right'), (4, 'right'), (4, 'last'), (5, 'last')]
        revisions = [(i, 0, a, e, 0, None) for i, (a, e) in enumerate(edges)]
        tickets = [(1, 1, 5, 0, None), (2, 1, 5, 0, 'left'), (3, 3, 5, 0, None)]
        self.check(accounts, revisions, tickets, [
            [1, [['Org', 1], ['Other', 5]]], [2, [['Org', 3], ['Other', 5]]],
            [3, [['Org', 0], ['Other', 6]]]])

    def test_differential_replay(self):
        for seed in [11, 37, 89]:
            rng = random.Random(seed)
            accounts = [(i*7, rng.choice([None, None, 'Red', 'red', 'B', ''])) for i in range(21)]
            ids = [a for a, _ in accounts]
            emails = ['  Mail' + str(i) + ' ' for i in range(18)] + ['Fuß', 'FUSS']
            revisions = []
            for claim in range(64):
                for rev in rng.sample(range(7), rng.randint(1, 4)):
                    lo = rng.randrange(-5, 8)
                    fields = (rng.choice(ids), rng.choice(emails), lo, rng.choice([None, lo + 1, lo + 7]))
                    revisions.append((claim, rev, *(fields if rng.random() > .15 else (None,)*4)))
            rng.shuffle(revisions)
            tickets = [(i, rng.choice(ids), rng.randrange(-5, 14), rng.choice([-1, 1, 3, 6]),
                        rng.choice(emails + [None])) for i in range(580)]
            self.check(accounts, revisions, tickets, by_search(accounts, revisions, tickets))

    def test_branching_directory_with_independent_evidence(self):
        # Regional directories branch. Some parent/child associations have a
        # second independent record from each endpoint. A dispute cuts an
        # entire branch even if the address has multiple supporting claims.
        n = 16_383
        anchors = {1: 'Central', n: 'East', n - 1: 'East', n // 3: 'West',
                   n // 4: 'Central', n // 5: 'West'}
        accounts = [(i, anchors.get(i)) for i in range(1, n + 1)]
        revisions = []
        for child in range(2, n + 1):
            for endpoint, divisor in [(child, 3), (child // 2, 5)]:
                copies = 2 if child % divisor == 0 else 1
                for _ in range(copies):
                    revisions.append((len(revisions), 0, endpoint, f'office{child}', 0, None))

        def path_to_root(node):
            path = set()
            while node > 1:
                path.add(node)
                node //= 2
            return path

        anchor_paths = {i: path_to_root(i) for i in anchors}
        rng = random.Random(119)
        tickets, expected = [], []
        for ticket in range(12_000):
            account = rng.randrange(1, n + 1)
            path = path_to_root(account)
            cut = rng.choice(sorted(path)) if path and ticket % 2 else rng.randrange(2, n + 1)
            tickets.append((ticket, account, ticket, 1, f'office{cut}'))
            common = {}
            for anchor, label in anchors.items():
                route = path ^ anchor_paths[anchor]
                if cut in route:
                    continue
                if label in common:
                    common[label].intersection_update(route)
                else:
                    common[label] = route
            # Each single-copy endpoint claim on every surviving route to a
            # label independently breaks its attribution when withdrawn.
            candidates = [
                [label, sum(int(node % 3 != 0) + int(node % 5 != 0) for node in links)]
                for label, links in sorted(common.items())
            ]
            expected.append([ticket, candidates])
        self.check(accounts, revisions, tickets, expected)

    def test_regional_bulk_export(self):
        # A line with anchored endpoints and a time-dependent return route.
        # Each dispute cuts a different edge. With the return route present,
        # both anchors remain reachable. Otherwise only one's own side does.
        n = 26000
        accounts = [(i, 'East' if i == 0 else 'West' if i == n else None) for i in range(n + 1)]
        revisions = []
        for i in range(n):
            for side in (0, 1):
                revisions.append((2*i + side, 0, i + side, 'edge' + str(i), -2, None))
        tickets, expected = [], []
        rng = random.Random(5741)
        for i in range(55000):
            if i % 5 == 0:
                claim = 2*n + 2*i
                relay = f'relay{i}'
                revisions.extend([(claim, 1, 0, relay, i, i + 3), (claim, 2, 0, relay, i + 1, i + 2),
                                  (claim + 1, 0, n, relay, i, i + 3)])
            when = (i*12007) % 55000
            cut, start, cutoff = rng.randrange(n), rng.randrange(n + 1), 1 + i % 2
            live = when % 5 < 3 if cutoff == 1 else when % 5 == 1
            disputed = None if i % 19 == 0 else ' EDGE' + str(cut) + ' '
            labels = ['East', 'West'] if live or disputed is None else [
                'East' if start <= cut else 'West']
            tickets.append((i, start, when, cutoff, disputed))
            if disputed is None:
                counts = [0, 0] if live else [2*start, 2*(n-start)]
            elif not live:
                counts = [2*start if start <= cut else 2*(n-start)]
            elif start <= cut:
                counts = [2*start, 2*start + 2]
            else:
                counts = [2*(n-start) + 2, 2*(n-start)]
            expected.append([i, [[label, count] for label, count in zip(labels, counts)]])
        self.check(accounts, revisions, tickets, expected)


if __name__ == '__main__':
    unittest.main(verbosity=2)
