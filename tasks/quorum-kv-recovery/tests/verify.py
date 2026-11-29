"""Outcome checks on isolated protocols using an independent KV history model."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import shutil
import sys
import tempfile
import time
import traceback

sys.path.insert(0, str(Path(__file__).resolve().parent))
from runtime import Simulation
from client import Client
from history import CheckBudgetExceeded, check


def put(identity, value):
    return {'request_id': identity, 'op': 'put', 'key': 'x', 'value': value}


def audit(sim):
    verdict = check(list(sim.histories.values()))
    assert verdict.linearizable, 'client history has no legal real-time KV execution'
    return asdict(verdict)


def ordinary(sim, client):
    assert client.request(put('first', 'A')) == {'old': None}
    assert client.request({'request_id': 'compare', 'op': 'cas', 'key': 'x',
                           'expected': None, 'value': 'B'}) == {'old': 'A', 'swapped': False}
    client.request(put('second', 'C'))
    assert client.request({'request_id': 'compare', 'op': 'cas', 'key': 'x',
                           'expected': None, 'value': 'B'}) == {'old': 'A', 'swapped': False}
    audit(sim)


def failover(sim, client, isolated):
    client.request(put('before', 'A'))
    others = [n for n in sim.members if n != isolated]
    sim.blocked = {(isolated, n) for n in others} | {(n, isolated) for n in others}
    client.settle(50)
    client.request(put('during', 'B'), others)
    call = sim.invoke(isolated, {'request_id': 'isolated-read', 'op': 'get', 'key': 'x'})
    client.settle(10)
    if call in sim.call_results:
        audit(sim)  # Returning B is legal if some protocol already knew it.
    sim.blocked.clear()
    client.settle(40)
    assert client.request({'request_id': 'after', 'op': 'get', 'key': 'x'}) == {'value': 'B'}
    audit(sim)


def lost_response(sim, client):
    command = put('lost', 'A')
    for node in sim.members:
        sim.invoke(node, command)
    for _ in range(50):
        sim.round(deliver_replies=False)
        while sim.replies:
            effect = sim.replies[0]
            sim.deliver_reply(drop=sim.calls[effect['call_id']] == 'lost')
    assert client.request({'request_id': 'observer', 'op': 'get', 'key': 'x'}) == {'value': 'A'}
    client.request(put('later', 'B'))
    for node in list(sim.workers):
        sim.stop(node)
    sim.start_all()
    client.settle(40)
    assert client.request(command) == {'old': None}
    assert client.request({'request_id': 'final', 'op': 'get', 'key': 'x'}) == {'value': 'B'}
    audit(sim)


def restart(sim, client):
    client.request(put('before', 'A'))
    for node in list(sim.workers):
        sim.stop(node)
    sim.start_all()
    client.settle(40)
    assert client.request({'request_id': 'read-after-reboot', 'op': 'get', 'key': 'x'}) == {'value': 'A'}
    assert client.request(put('before', 'A')) == {'old': None}
    audit(sim)


def majority_only(sim, client):
    client.request(put('before', 'A'))
    stop = (len(sim.members) - 1) // 2
    for node in sim.members[:stop]:
        sim.stop(node)
    client.settle(55)
    survivors = sim.members[stop:]
    assert client.request(put('after', 'B'), survivors) == {'old': 'A'}
    audit(sim)


def reordered(sim, client):
    command = put('reordered', 'A')
    for node in sim.members:
        sim.invoke(node, command)
    for i in range(40):
        for node in list(sim.workers):
            sim.step(node, {'type': 'tick'})
        for j in range(min(12, len(sim.network))):
            index = len(sim.network) - 1 if (i + j) % 3 else 0
            sim.deliver(index, duplicate=(j == 0 and i % 4 == 0), drop=(j == 1 and i % 5 == 0))
        while sim.replies:
            sim.deliver_reply()
        audit(sim)
    client.settle(50)
    assert client.request(command) == {'old': None}
    assert client.request({'request_id': 'read', 'op': 'get', 'key': 'x'}) == {'value': 'A'}
    audit(sim)


def acknowledged_storage_loss(sim, client, survivor):
    client.request(put('baseline', 'A'))
    client.settle(15)
    while sim.network:
        sim.deliver()
    while sim.replies:
        sim.deliver_reply()
    command = put('possibly-acknowledged', 'B')
    for node in sim.members:
        sim.invoke(node, command)
    # Other nodes can emit an acknowledgement and then lose their volatile
    # state before the following persist effect. Keep emitted envelopes alive.
    for _ in range(150):
        if not sim.network:
            break
        target = sim.network[0]['target']
        sim.deliver(crash_after=1 if target != survivor else None)
    while sim.replies:
        sim.deliver_reply()
    audit(sim)
    for node in list(sim.workers):
        sim.stop(node)
    for node in sim.members:
        if node != survivor:
            sim.start(node)
    client.settle(50)
    client.request({'request_id': 'observe-after-storage-loss', 'op': 'get', 'key': 'x'})
    audit(sim)
    assert client.request(command) == {'old': 'A'}
    audit(sim)


def election_freshness(sim, client):
    client.request(put('baseline', 'A'))
    client.settle(20)
    old, companion = sim.members[0], sim.members[-1]
    minority = [old, companion]
    majority = [n for n in sim.members if n not in minority]
    sim.blocked = {(a, b) for a in minority for b in majority} | {(b, a) for a in minority for b in majority}
    for i in range(12):
        sim.invoke(old, {'request_id': f'uncommitted-noise-{i}', 'op': 'put',
                         'key': 'noise', 'value': str(i)})
    client.settle(45)
    client.request(put('new-term-write', 'B'), majority)
    sim.stop(old)
    sim.start(old)
    # Advance this isolated node through two election timeouts, while retaining
    # its actual outbound messages. Other nodes see no forged protocol data.
    for _ in range(30):
        sim.step(old, {'type': 'tick'})
    sim.blocked.clear()
    client.settle(70)
    assert client.request({'request_id': 'read-preserved-write', 'op': 'get', 'key': 'x'}) == {'value': 'B'}
    audit(sim)


def duplicate_election_partition(sim, client):
    client.request(put('committed', 'A'))
    client.settle(15)
    minority, majority = sim.members[-2:], sim.members[:-2]
    sim.blocked = {(a, b) for a in minority for b in majority} | {(b, a) for a in minority for b in majority}
    for i in range(45):
        for node in list(sim.workers):
            sim.step(node, {'type': 'tick'})
        for _ in range(min(35, len(sim.network))):
            # Duplicate actual emitted envelopes; do not forge protocol bodies.
            if sim.network[0]['source'] in minority and sim.network[0]['target'] in minority:
                sim.deliver(0, duplicate=True)
                sim.deliver(0, duplicate=True)
            sim.deliver(0)
        while sim.replies:
            sim.deliver_reply()
        audit(sim)
    client.request(put('majority-update', 'B'), majority)
    sim.blocked.clear()
    client.settle(65)
    assert client.request({'request_id': 'post-election-read', 'op': 'get', 'key': 'x'}) == {'value': 'B'}
    audit(sim)


def concurrent_cas(sim, client):
    commands = [{'request_id': f'contender-{i}', 'op': 'cas', 'key': 'x',
                 'expected': None, 'value': value} for i, value in enumerate(['A', 'B'])]
    for node in reversed(sim.members):
        for command in commands:
            sim.invoke(node, command)
    for _ in range(20):
        for node in list(sim.workers):
            sim.step(node, {'type': 'tick'})
        for index in range(min(10, len(sim.network))):
            sim.deliver(-1 if index % 3 else 0)
        while sim.replies:
            sim.deliver_reply()
        audit(sim)
    client.settle(40)
    results = [client.request(command) for command in commands]
    audit(sim)
    assert sum(result['swapped'] for result in results) == 1


def election_read_fence(sim, client):
    command = put('acknowledged-before-failover', 'A')
    for node in sim.members:
        sim.invoke(node, command)
    stopped = None
    for _ in range(100):
        for node in list(sim.workers):
            sim.step(node, {'type': 'tick'})
        for _ in range(100):
            if sim.replies:
                while sim.replies:
                    effect = sim.deliver_reply()
                    if effect['type'] == 'reply':
                        # Observe which worker emitted the business reply;
                        # no protocol role, term or message body is inspected.
                        stopped = next(t['node'] for t in reversed(sim.trace)
                                       if t['kind'] == 'effect' and t['effect'] == effect)
                        break
                if stopped is not None:
                    break
            if not sim.network:
                break
            sim.deliver()
        if stopped is not None:
            break
    assert stopped is not None, 'healthy cluster failed to acknowledge write'
    sim.stop(stopped)
    while sim.network:
        sim.deliver(drop=True)
    survivors = [node for node in sim.members if node != stopped]
    # Attempt fresh reads throughout election, before any explicit new write.
    reads = []
    for i in range(65):
        for node in survivors:
            reads.append(sim.invoke(node, {'request_id': f'election-read-{i}-{node}',
                                          'op': 'get', 'key': 'x'}))
        sim.round()
        for call in reads:
            if call in sim.call_results:
                assert sim.call_results[call] == {'value': 'A'}
        audit(sim)
    assert any(call in sim.call_results for call in reads), 'stable majority never completed a read'


def interrupted_clients(sim, client, cut):
    command = {'request_id': 'interrupted-cas', 'op': 'cas', 'key': 'x',
               'expected': None, 'value': 'A'}
    for node in sim.members:
        sim.invoke(node, command, crash_after=cut)
        if node not in sim.workers:
            sim.start(node)
        client.settle(35)
        audit(sim)
    assert client.request(command) == {'old': None, 'swapped': True}
    client.request(put('after-interruption', 'B'))
    assert client.request(command) == {'old': None, 'swapped': True}
    assert client.request({'request_id': 'verify', 'op': 'get', 'key': 'x'}) == {'value': 'B'}
    audit(sim)


def interrupted_messages(sim, client):
    command = put('uncertain-during-faults', 'A')
    for node in sim.members:
        sim.invoke(node, command)
    terminated = 0
    for round_index in range(35):
        for node in list(sim.workers):
            sim.step(node, {'type': 'tick'})
        for index in range(min(12, len(sim.network))):
            target = sim.network[0]['target']
            sim.deliver(crash_after=(1 if index == 0 and round_index % 4 == 0 else None))
            if target not in sim.workers:
                terminated += 1
                sim.start(target)
        while sim.replies:
            sim.deliver_reply()
        audit(sim)
    client.settle(55)
    assert client.request(command) == {'old': None}
    assert client.request({'request_id': 'verify', 'op': 'get', 'key': 'x'}) == {'value': 'A'}
    sim.record('fault-coverage', terminated_workers=terminated)


CASES = [('conditional-retry', ordinary), ('lost-response-restart', lost_response),
         ('all-node-restart', restart), ('majority-availability', majority_only),
         ('five-node-majority', majority_only), ('reordered-duplicate-messages', reordered)]
CASES += [(f'partition-{node}', lambda s, c, n=node: failover(s, c, n)) for node in ['a', 'b', 'c']]
CASES += [(f'client-effects-cut-{cut}', lambda s, c, k=cut: interrupted_clients(s, c, k)) for cut in range(4)]
CASES += [('message-effects-recovery', interrupted_messages)]
CASES += [('concurrent-cas-history', concurrent_cas), ('new-election-read-fence', election_read_fence)]
CASES += [('five-node-duplicate-election', duplicate_election_partition)]
CASES += [('five-node-election-freshness', election_freshness)]
CASES += [(f'ack-storage-loss-{node}', lambda s, c, n=node: acknowledged_storage_loss(s, c, n))
          for node in ['a', 'b', 'c']]


from reconfiguration import CASES as CONFIG_CASES
CASES += CONFIG_CASES
from prefix_transfer import partial_prefix_case


def prefix_case(sim, client):
    def audit_x(s):
        rows = [r for r in s.histories.values() if r['request'].get('key') == 'x']
        assert check(rows).linearizable
    partial_prefix_case(sim, client, audit_x)


CASES += [('matched-prefix-transfer', prefix_case)]
from uninformed_voters import CASES as UNINFORMED_CASES
CASES += UNINFORMED_CASES
from migration_partitions import partition_cas as rotated_partition_cas
CASES += [(f'config-rotated-{side}-{prefix}', lambda s, c, a=side, p=prefix: rotated_partition_cas(s, c, p, a))
          for side in ['ac', 'bc'] for prefix in [0, 4, 12, 32]]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--app', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--stop-on-failure', action='store_true')
    parser.add_argument('--case', action='append', help='Author diagnostic selection; default all cases')
    args = parser.parse_args()
    assert not args.case or set(args.case) <= {name for name, _ in CASES}, 'unknown case selection'
    args.output.mkdir(parents=True, exist_ok=True)
    rows = []
    with tempfile.TemporaryDirectory() as temp:
        app = Path(temp) / 'app'
        shutil.copytree(args.app, app, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        for name, function in CASES:
            if args.case and name not in args.case:
                continue
            started = time.monotonic()
            members = ['east', 'north', 'west', 'south', 'center'] if name.startswith(('five-node-', 'config-')) else ['a', 'b', 'c']
            if name.startswith('config-'):
                members = list('abcde')
            sim = Simulation(app, members, worker=Path(__file__).with_name('worker.py'),
                             initial_voters=['a', 'b', 'c'] if name.startswith('config-') else members)
            try:
                sim.start_all()
                client = Client(sim)
                client.settle(35)
                function(sim, client)
                details = audit(sim)
                row = {'case': name, 'passed': True, 'details': details}
            except CheckBudgetExceeded:
                raise  # Never turn checker uncertainty into a capability failure.
            except Exception as error:
                row = {'case': name, 'passed': False, 'exception_type': type(error).__name__,
                       'error': str(error), 'traceback': traceback.format_exc()}
            finally:
                sim.close()
            row['seconds'] = round(time.monotonic() - started, 4)
            rows.append(row)
            destination = args.output / name
            destination.mkdir(exist_ok=True)
            (destination / 'history.json').write_text(json.dumps(list(sim.histories.values()), indent=2))
            (destination / 'trace.json').write_text(json.dumps(sim.trace, indent=2))
            print(('PASS ' if row['passed'] else 'FAIL ') + name, flush=True)
            if args.stop_on_failure and not row['passed']:
                break
    expected_count = sum(not args.case or n in args.case for n, _ in CASES)
    reward = int(all(r['passed'] for r in rows) and len(rows) == expected_count)
    report = {'reward': reward, 'passed': sum(r['passed'] for r in rows), 'total': len(rows),
              'total_available': len(CASES), 'selected_cases': args.case,
              'cases': rows, 'stage': 'v3 bounded outcome verifier'}
    (args.output / 'report.json').write_text(json.dumps(report, indent=2))
    (args.output / 'reward.txt').write_text(f'{reward}\n')
    return 0 if reward else 1


if __name__ == '__main__':
    raise SystemExit(main())
