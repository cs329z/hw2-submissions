"""Behavioral acceptance tests. No dependence on the implementation's schema."""
import copy
import json
import multiprocessing as mp
import os
from pathlib import Path
import random
import sqlite3
import tempfile
import time
import unittest
from ledger import Ledger


def dep(eid, account, seq, amount):
    return dict(id=eid, kind='deposit', account=account, seq=seq, amount=amount)


def transfer(eid, source, target, source_seq, target_seq, amount):
    return dict(id=eid, kind='transfer', source=source, target=target,
                source_seq=source_seq, target_seq=target_seq, amount=amount)


def worker(path, batch, events, start, output):
    start.wait(15)
    try:
        ledger = Ledger(path)
        result = ledger.ingest(batch, events)
        ledger.close()
        output.put(('ok', result))
    except BaseException as exc:
        output.put((type(exc).__name__, str(exc)))


def interrupt_worker(path, events, ready):
    ledger = Ledger(path)
    ready.set()
    ledger.ingest('interrupted', events)
    ledger.close()


def sequential_expected(history, accepted):
    # History is generated in a known valid causal order, independently of arrival.
    names = set()
    for e in history:
        if e['id'] in accepted:
            names.update([e['account']] if e['kind'] == 'deposit' else [e['source'], e['target']])
    state = {n: {'balance': 0, 'seq': 0} for n in sorted(names)}
    applied = []
    for e in history:
        if e['id'] not in accepted:
            continue
        if e['kind'] == 'deposit':
            a = state[e['account']]
            if a['seq'] + 1 == e['seq']:
                a['balance'] += e['amount']
                a['seq'] += 1
                applied.append(e['id'])
        else:
            a, b = state[e['source']], state[e['target']]
            if a['seq'] + 1 == e['source_seq'] and b['seq'] + 1 == e['target_seq'] and a['balance'] >= e['amount']:
                a['balance'] -= e['amount']
                b['balance'] += e['amount']
                a['seq'] += 1
                b['seq'] += 1
                applied.append(e['id'])
    return {'accounts': state, 'applied': sorted(applied), 'pending': sorted(accepted - set(applied))}


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = str(Path(self.temp.name) / 'ledger.db')
        self.ledger = Ledger(self.path)
        self.addCleanup(lambda: self.ledger.close())

    def test_01_empty_and_basic_transfer(self):
        self.assertEqual(self.ledger.snapshot(), dict(accounts={}, applied=[], pending=[]))
        d, t = dep('d', 'a', 1, 10), transfer('t', 'a', 'b', 2, 1, 7)
        self.ledger.ingest('fund', [d])
        self.assertEqual(self.ledger.ingest('send', [t]), {
            'accounts': {'a': {'balance': 3, 'seq': 2}, 'b': {'balance': 7, 'seq': 1}},
            'applied': ['d', 't'], 'pending': []})

    def test_02_late_predecessor_releases_pending(self):
        t = transfer('t', 'a', 'b', 2, 1, 7)
        pending = self.ledger.ingest('early', [t])
        self.assertEqual(pending['pending'], ['t'])
        self.assertEqual(pending['accounts'], {'a': {'balance': 0, 'seq': 0}, 'b': {'balance': 0, 'seq': 0}})
        got = self.ledger.ingest('late', [dep('d', 'a', 1, 10)])
        self.assertEqual(got['pending'], [])
        self.assertEqual(got['accounts']['b'], {'balance': 7, 'seq': 1})

    def test_03_target_sequence_gap(self):
        self.ledger.ingest('one', [dep('a', 'a', 1, 10)])
        t = transfer('t', 'a', 'b', 2, 2, 5)
        self.assertEqual(self.ledger.ingest('two', [t])['pending'], ['t'])
        result = self.ledger.ingest('three', [dep('b', 'b', 1, 3)])
        self.assertEqual(result['accounts'], {'a': {'balance': 5, 'seq': 2}, 'b': {'balance': 8, 'seq': 2}})

    def test_04_fixed_point_reverse_chain(self):
        history = [dep('z0', 'a', 1, 50), transfer('y1', 'a', 'b', 2, 1, 40),
                   transfer('x2', 'b', 'c', 2, 1, 30), transfer('w3', 'c', 'a', 2, 3, 20)]
        for i, event in enumerate(reversed(history)):
            result = self.ledger.ingest(str(i), [event])
        self.assertEqual(result, sequential_expected(history, {e['id'] for e in history}))

    def test_05_insufficient_funds_no_partial_transfer(self):
        events = [dep('d', 'a', 1, 3), transfer('t', 'a', 'b', 2, 1, 4), dep('later', 'a', 3, 9)]
        result = self.ledger.ingest('b', events)
        self.assertEqual(result['accounts'], {'a': {'balance': 3, 'seq': 1}, 'b': {'balance': 0, 'seq': 0}})
        self.assertEqual(result['pending'], ['later', 't'])

    def test_06_cycles_remain_pending(self):
        result = self.ledger.ingest('cycle', [transfer('t1', 'a', 'b', 1, 2, 1),
                                             transfer('t2', 'b', 'a', 1, 2, 1)])
        self.assertEqual(result['applied'], [])
        self.assertEqual(result['pending'], ['t1', 't2'])
        self.assertEqual(result['accounts'], {'a': {'balance': 0, 'seq': 0}, 'b': {'balance': 0, 'seq': 0}})

    def test_07_event_deduplication(self):
        d = dep('d', 'a', 1, 20)
        self.ledger.ingest('one', [d, d, dict(reversed(list(d.items())))])
        result = self.ledger.ingest('two', [d])
        self.assertEqual(result['accounts']['a']['balance'], 20)
        self.assertEqual(result['applied'], ['d'])

    def test_08_event_id_conflict(self):
        d = dep('d', 'a', 1, 20)
        before = self.ledger.ingest('one', [d])
        for changed in [dep('d', 'b', 1, 20), dep('d', 'a', 1, 21)]:
            with self.assertRaises(ValueError):
                self.ledger.ingest('bad', [changed])
            self.assertEqual(self.ledger.snapshot(), before)
        with self.assertRaises(ValueError):
            self.ledger.ingest('conflict-in-batch', [dep('x', 'b', 1, 1), dep('x', 'b', 1, 2)])

    def test_09_sequence_conflicts_include_pending_and_transfer_target(self):
        before = self.ledger.ingest('pending', [transfer('t', 'a', 'b', 3, 4, 2)])
        for e in [dep('x', 'a', 3, 5), dep('y', 'b', 4, 5)]:
            with self.assertRaises(ValueError):
                self.ledger.ingest('bad', [e])
            self.assertEqual(self.ledger.snapshot(), before)
        with self.assertRaises(ValueError):
            self.ledger.ingest('internal', [dep('x', 'c', 1, 1), dep('y', 'c', 1, 1)])

    def test_10_batch_retry_is_set_and_returns_current_snapshot(self):
        a, b = dep('a', 'a', 1, 10), dep('b', 'b', 1, 4)
        self.ledger.ingest('batch', [a, b, a])
        current = self.ledger.ingest('new', [transfer('t', 'a', 'b', 2, 2, 3)])
        self.assertEqual(self.ledger.ingest('batch', [dict(reversed(list(b.items()))), a]), current)
        with self.assertRaises(ValueError):
            self.ledger.ingest('batch', [a])
        self.assertEqual(self.ledger.snapshot(), current)

    def test_11_empty_batch_receipt_is_durable(self):
        self.ledger.ingest('empty', [])
        self.ledger.close()
        self.ledger = Ledger(self.path)
        with self.assertRaises(ValueError):
            self.ledger.ingest('empty', [dep('x', 'a', 1, 1)])
        self.assertEqual(self.ledger.snapshot()['accounts'], {})

    def test_12_invalid_records_atomic_and_failed_batch_reusable(self):
        base = dep('d', 'a', 1, 3)
        invalid = [None, [], {}, dict(base, extra=1), {k:v for k,v in base.items() if k != 'id'},
                   dict(base, kind='refund'), dict(base, id=''), dict(base, account=''),
                   dict(base, seq=True), dict(base, amount=False), dict(base, seq=1.0),
                   dict(base, amount=3.0), dict(base, seq=0), dict(base, amount=-1),
                   dict(base, id=1), dict(base, account=[]),
                   transfer('t', 'a', 'a', 1, 2, 1), transfer('t', 'a', 'b', 1, True, 1)]
        before = self.ledger.snapshot()
        for i, event in enumerate(invalid):
            with self.subTest(case=i):
                with self.assertRaises(ValueError):
                    self.ledger.ingest('retry', [dep('valid-first', 'z', 1, 10), event])
                self.assertEqual(self.ledger.snapshot(), before)
        self.assertEqual(self.ledger.ingest('retry', [base])['applied'], ['d'])
        for bad_batch in ['', None, 2, True]:
            with self.assertRaises(ValueError):
                self.ledger.ingest(bad_batch, [])
        for bad_events in [None, {}, (), 'events']:
            with self.assertRaises(ValueError):
                self.ledger.ingest('bad-type', bad_events)

    def test_13_late_conflict_rolls_back_everything(self):
        before = self.ledger.ingest('seed', [dep('seed', 'a', 1, 10)])
        with self.assertRaises(ValueError):
            self.ledger.ingest('retry', [dep('new', 'b', 1, 5), dep('bad', 'a', 1, 3)])
        self.assertEqual(self.ledger.snapshot(), before)
        result = self.ledger.ingest('retry', [dep('replacement', 'b', 1, 7)])
        self.assertEqual(result['accounts']['b']['balance'], 7)
        self.assertNotIn('new', result['applied'])

    def test_14_restart_retains_pending_and_receipts(self):
        pending = transfer('t', 'a', 'b', 2, 1, 7)
        self.ledger.ingest('pending', [pending])
        self.ledger.close()
        self.ledger = Ledger(self.path)
        result = self.ledger.ingest('fund', [dep('d', 'a', 1, 10)])
        self.ledger.close()
        self.ledger = Ledger(self.path)
        self.assertEqual(self.ledger.snapshot(), result)
        self.assertEqual(self.ledger.ingest('pending', [pending]), result)

    def test_15_existing_instances_see_new_commits(self):
        second = Ledger(self.path)
        try:
            first = self.ledger.ingest('a', [dep('d', 'a', 1, 10)])
            self.assertEqual(second.snapshot(), first)
            updated = second.ingest('b', [dep('e', 'a', 2, 2)])
            self.assertEqual(self.ledger.snapshot(), updated)
        finally:
            second.close()

    def test_16_inputs_and_snapshots_are_detached(self):
        events = [dep('d', 'a', 1, 2)]
        original = copy.deepcopy(events)
        result = self.ledger.ingest('b', events)
        self.assertEqual(events, original)
        result['accounts']['a']['balance'] = -99
        result['applied'].clear()
        events[0]['amount'] = 500
        self.assertEqual(self.ledger.snapshot()['accounts']['a']['balance'], 2)
        self.assertEqual(self.ledger.snapshot()['applied'], ['d'])

    def test_17_exact_names_sorted_output_and_large_integers(self):
        names = ['é', 'e\u0301', 'a ', 'a', 'A', "x' OR 1=1 --", '東京']
        result = self.ledger.ingest('quoted\"batch', [dep(str(i), name, 1, 10**25 + i) for i, name in enumerate(names)])
        self.assertEqual(list(result['accounts']), sorted(names))
        for i, name in enumerate(names):
            self.assertEqual(result['accounts'][name]['balance'], 10**25+i)

    def test_18_generated_out_of_order_histories(self):
        for seed in range(8):
            rng = random.Random(seed)
            names = [f'{seed}-{i}' for i in range(6)]
            balances = dict.fromkeys(names, 0)
            seq = dict.fromkeys(names, 0)
            history = []
            for i in range(70):
                source, target = rng.sample(names, 2)
                eid = f'{seed}-{rng.randrange(10**12):012}-{i}'
                if balances[source] == 0 or rng.random() < 0.35:
                    amount = rng.randint(1, 100)
                    seq[source] += 1
                    history.append(dep(eid, source, seq[source], amount))
                    balances[source] += amount
                else:
                    amount = rng.randint(1, balances[source])
                    seq[source] += 1
                    seq[target] += 1
                    history.append(transfer(eid, source, target, seq[source], seq[target], amount))
                    balances[source] -= amount
                    balances[target] += amount
            shuffled = history.copy()
            rng.shuffle(shuffled)
            isolated = Ledger(str(Path(self.temp.name) / f'random-{seed}.db'))
            try:
                accepted = set()
                for j in range(0, len(shuffled), 7):
                    chunk = shuffled[j:j+7]
                    accepted.update(e['id'] for e in chunk)
                    result = isolated.ingest(str(j), chunk + chunk[:1])
                    self.assertEqual(result, sequential_expected(history, accepted))
            finally:
                isolated.close()

    def run_workers(self, specs, path=None):
        ctx = mp.get_context('spawn')
        start, output = ctx.Event(), ctx.Queue()
        processes = [ctx.Process(target=worker, args=(path or self.path, batch, events, start, output))
                     for batch, events in specs]
        for p in processes:
            p.start()
        try:
            start.set()
            results = [output.get(timeout=25) for _ in processes]
            for p in processes:
                p.join(5)
                self.assertFalse(p.is_alive(), 'worker did not finish')
            return results
        finally:
            for p in processes:
                if p.is_alive():
                    p.kill()
                p.join()
            output.close()

    def test_19_concurrent_fresh_construction_and_distinct_writers(self):
        fresh = str(Path(self.temp.name) / 'fresh.db')
        specs = [(f'b{i}', [dep(f'd{i}', f'a{i}', 1, i+1)]) for i in range(6)]
        results = self.run_workers(specs, fresh)
        self.assertTrue(all(r[0] == 'ok' for r in results), results)
        ledger = Ledger(fresh)
        try:
            self.assertEqual(len(ledger.snapshot()['applied']), 6)
            self.assertEqual(sum(a['balance'] for a in ledger.snapshot()['accounts'].values()), 21)
        finally:
            ledger.close()

    def test_20_concurrent_duplicate_delivery(self):
        event = dep('d', 'a', 1, 100)
        results = self.run_workers([(str(i), [event]) for i in range(6)])
        self.assertTrue(all(r[0] == 'ok' for r in results), results)
        self.assertEqual(self.ledger.snapshot()['accounts']['a']['balance'], 100)

    def test_21_concurrent_conflicts_have_one_winner(self):
        results = self.run_workers([('left', [dep('d1', 'a', 1, 10)]), ('right', [dep('d2', 'a', 1, 20)])])
        self.assertEqual(sorted(r[0] for r in results), ['ValueError', 'ok'])
        self.assertEqual(len(self.ledger.snapshot()['applied']), 1)
        self.assertIn(self.ledger.snapshot()['accounts']['a']['balance'], [10, 20])

    def test_22_short_write_contention(self):
        ctx = mp.get_context('spawn')
        start, output = ctx.Event(), ctx.Queue()
        blocker = sqlite3.connect(self.path)
        blocker.execute('BEGIN IMMEDIATE')
        process = ctx.Process(target=worker, args=(self.path, 'b', [dep('d', 'a', 1, 2)], start, output))
        process.start()
        try:
            start.set()
            time.sleep(0.3)
            blocker.rollback()
            result = output.get(timeout=15)
            self.assertEqual(result[0], 'ok', result)
        finally:
            blocker.close()
            process.join(5)
            if process.is_alive():
                process.kill()
                process.join()
            output.close()

    def test_23_process_interruption_is_atomic(self):
        before = self.ledger.ingest('seed', [dep('seed', 'seed', 1, 1)])
        events = [dep(f'bulk-{i}', f'account-{i}', 1, i+1) for i in range(600)]
        ctx = mp.get_context('spawn')
        ready = ctx.Event()
        process = ctx.Process(target=interrupt_worker, args=(self.path, events, ready))
        process.start()
        try:
            self.assertTrue(ready.wait(15))
            time.sleep(0.01)
            if process.is_alive():
                process.kill()
            process.join(5)
            observed = self.ledger.snapshot()
            # Either side of the commit is legal; no partial journal is legal.
            if observed != before:
                self.assertEqual(len(observed['applied']), 601)
                self.assertEqual(len(observed['accounts']), 601)
            after = self.ledger.ingest('interrupted', events)
            self.assertEqual(len(after['applied']), 601)
            self.assertEqual(sum(v['balance'] for v in after['accounts'].values()), 1 + 600*601//2)
        finally:
            if process.is_alive():
                process.kill()
            process.join()

    def test_24_readers_observe_whole_transfers(self):
        self.ledger.ingest('fund', [dep('fund', 'a', 1, 1000)])
        events = []
        aseq, bseq = 1, 0
        for i in range(60):
            aseq += 1
            bseq += 1
            events.append(transfer(f't{i:03}', 'a', 'b', aseq, bseq, 1))
        ctx = mp.get_context('spawn')
        start, output = ctx.Event(), ctx.Queue()
        process = ctx.Process(target=worker, args=(self.path, 'all', events, start, output))
        process.start()
        try:
            start.set()
            deadline = time.monotonic() + 15
            while process.is_alive() and time.monotonic() < deadline:
                state = self.ledger.snapshot()
                accounts = state['accounts']
                total = sum(a['balance'] for a in accounts.values())
                self.assertEqual(total, 1000)
                self.assertIn(len(state['applied']), [1, 61])
                if 'b' in accounts:
                    self.assertEqual(accounts['a']['seq'], accounts['b']['seq'] + 1)
                time.sleep(0.002)
            self.assertEqual(output.get(timeout=2)[0], 'ok')
        finally:
            process.join(2)
            if process.is_alive():
                process.kill()
                process.join()
            output.close()


if __name__ == '__main__':
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(LedgerTests))
    log_dir = Path(os.environ.get('VERIFIER_LOG_DIR', '/logs/verifier'))
    if log_dir.is_dir():
        (log_dir / 'checks.json').write_text(json.dumps({
            'tests_run': result.testsRun, 'passed': result.testsRun - len(result.failures) - len(result.errors),
            'failures': [{'test': str(t), 'traceback': text} for t, text in result.failures],
            'errors': [{'test': str(t), 'traceback': text} for t, text in result.errors],
        }, indent=2))
    raise SystemExit(not result.wasSuccessful())
