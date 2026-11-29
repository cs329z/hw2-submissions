"""Transport-only draft migration scenarios. No candidate state inspected."""
from history import check


def audit(sim):
    assert check(list(sim.histories.values())).linearizable


def config(client, identity, voters):
    request = {'request_id': identity, 'op': 'reconfigure', 'voters': list(voters)}
    assert client.request(request) == {'voters': sorted(voters)}
    return request


def put(client, identity, value, targets=None):
    return client.request({'request_id': identity, 'op': 'put', 'key': 'x', 'value': value}, targets)


def get(client, identity, targets=None):
    return client.request({'request_id': identity, 'op': 'get', 'key': 'x'}, targets)


def only(sim, nodes):
    for node in list(sim.workers):
        if node not in nodes:
            sim.stop(node)
    for node in nodes:
        if node not in sim.workers:
            sim.start(node)


def migration(sim, client):
    assert put(client, 'first', '10') == {'old': None}
    config(client, 'replace', 'cde')
    only(sim, 'de')
    assert get(client, 'after', ['d', 'e']) == {'value': '10'}
    assert client.request({'request_id': 'cas', 'op': 'cas', 'key': 'x',
                           'expected': '10', 'value': '20'}, ['d', 'e']) == {'old': '10', 'swapped': True}
    assert get(client, 'final', ['d', 'e']) == {'value': '20'}
    audit(sim)


def consecutive(sim, client):
    command = {'request_id': 'first', 'op': 'put', 'key': 'x', 'value': '1'}
    assert client.request(command) == {'old': None}
    first_config = config(client, 'R1', 'cde')
    only(sim, 'de')
    assert put(client, 'second', '2', ['d', 'e']) == {'old': '1'}
    sim.start('a')
    sim.start('b')
    config(client, 'R2', 'abd')
    only(sim, 'ab')
    assert get(client, 'after-two', ['a', 'b']) == {'value': '2'}
    assert client.request(first_config, ['a', 'b']) == {'voters': list('cde')}
    assert client.request(command, ['a', 'b']) == {'old': None}
    assert client.request({'request_id': 'final-cas', 'op': 'cas', 'key': 'x',
                           'expected': '2', 'value': '3'}, ['a', 'b']) == {'old': '2', 'swapped': True}
    assert get(client, 'final', ['a', 'b']) == {'value': '3'}
    audit(sim)


def expansion_contraction(sim, client):
    put(client, 'first', 'A')
    config(client, 'expand', 'abcde')
    config(client, 'contract', 'bde')
    only(sim, 'de')
    assert get(client, 'after', ['d', 'e']) == {'value': 'A'}
    audit(sim)


def lost_reply(sim, client):
    put(client, 'first', 'A')
    command = {'request_id': 'lost-config', 'op': 'reconfigure', 'voters': list('cde')}
    for node in sim.members:
        sim.invoke(node, command)
    for _ in range(60):
        sim.round(deliver_replies=False)
        while sim.replies:
            sim.deliver_reply(drop=True)
    # Both old and requested majorities survive until the first observed ack.
    for node in list(sim.workers):
        sim.stop(node)
    sim.start_all()
    assert client.request(command) == {'voters': list('cde')}
    only(sim, 'de')
    assert get(client, 'after', ['d', 'e']) == {'value': 'A'}
    audit(sim)


def client_cut(sim, client, cut):
    put(client, 'first', 'A')
    command = {'request_id': 'cut-config', 'op': 'reconfigure', 'voters': list('cde')}
    for node in sim.members:
        sim.invoke(node, command, crash_after=cut)
        if node not in sim.workers:
            sim.start(node)
        client.settle(15)
        audit(sim)
    assert client.request(command) == {'voters': list('cde')}
    only(sim, 'de')
    assert get(client, 'after', ['d', 'e']) == {'value': 'A'}
    audit(sim)


def partial_availability(sim, client):
    put(client, 'first', 'A')
    # old abc majority a/c; target cde majority c/d. No all-U majority dependency
    # remains after the response, when only c/d survive.
    only(sim, 'acd')
    config(client, 'replace', 'cde')
    only(sim, 'cd')
    assert get(client, 'after', ['c', 'd']) == {'value': 'A'}
    audit(sim)


CASES = [('config-complete-migration', migration),
         ('config-consecutive-rejoin-history', consecutive),
         ('config-expand-contract', expansion_contraction),
         ('config-lost-reply-all-restart', lost_reply),
         ('config-partial-availability', partial_availability)]
CASES += [(f'config-client-cut-{cut}', lambda s, c, k=cut: client_cut(s, c, k)) for cut in range(5)]


def partition_cas(sim, client, prefix):
    put(client, 'baseline', '0')
    command = {'request_id': 'partition-change', 'op': 'reconfigure', 'voters': list('cde')}
    for node in sim.members:
        sim.invoke(node, command)
    for _ in range(prefix):
        if sim.network:
            sim.deliver()
    sim.blocked = {(a, b) for a in 'ab' for b in 'cde'} | {(b, a) for a in 'ab' for b in 'cde'}
    commands = [{'request_id': f'contender-{i}', 'op': 'cas', 'key': 'x',
                 'expected': '0', 'value': str(i)} for i in (1, 2)]
    for i in range(35):
        for node in 'ab':
            sim.invoke(node, commands[0])
        for node in 'de':
            sim.invoke(node, commands[1])
        sim.round()
        audit(sim)
    sim.blocked.clear()
    assert client.request(command) == {'voters': list('cde')}
    results = [client.request(r) for r in commands]
    assert sum(r['swapped'] for r in results) == 1
    only(sim, 'de')
    assert get(client, 'final', ['d', 'e'])['value'] in ('1', '2')
    audit(sim)


def message_cut(sim, client, cut):
    put(client, 'baseline', 'A')
    command = {'request_id': 'message-change', 'op': 'reconfigure', 'voters': list('cde')}
    for node in sim.members:
        sim.invoke(node, command)
    for i in range(35):
        for node in sim.members:
            sim.step(node, {'type': 'tick'})
        for j in range(min(15, len(sim.network))):
            target = sim.network[0]['target']
            sim.deliver(crash_after=cut if j == 0 and i % 7 == 0 else None)
            if target not in sim.workers:
                sim.start(target)
        while sim.replies:
            sim.deliver_reply()
        audit(sim)
    assert client.request(command) == {'voters': list('cde')}
    only(sim, 'de')
    assert get(client, 'final', ['d', 'e']) == {'value': 'A'}
    audit(sim)


def resurrection(sim, client, removed):
    put(client, 'baseline', 'A')
    for _ in range(4):
        sim.step(removed, {'type': 'tick'})
    held = [m for m in sim.network if m['source'] == removed]
    sim.network = [m for m in sim.network if m['source'] != removed]
    target = sorted((set('abc') - {removed}))[:1] + ['d', 'e']
    config(client, 'remove-old', target)
    only(sim, 'de')
    assert put(client, 'new-value', 'B', ['d', 'e']) == {'old': 'A'}
    sim.start(removed)
    sim.network.extend(held)
    client.settle(75)
    # Leave the resurrected outsider alive: it may not starve the current set.
    for node in list(sim.workers):
        if node not in ['d', 'e', removed]:
            sim.stop(node)
    assert get(client, 'after-resurrection', ['d', 'e']) == {'value': 'B'}
    audit(sim)


def lagging(sim, client):
    sim.blocked = {(a, b) for a in 'abc' for b in 'de'} | {(b, a) for a in 'abc' for b in 'de'}
    first = {'request_id': 'old-first', 'op': 'cas', 'key': 'x', 'expected': None, 'value': 'A'}
    assert client.request(first, list('abc')) == {'old': None, 'swapped': True}
    for i in range(20):
        put(client, f'old-{i}', f'V{i}', list('abc'))
    command = {'request_id': 'catch-up-change', 'op': 'reconfigure', 'voters': list('cde')}
    for node in sim.members:
        sim.invoke(node, command)
    client.settle(20)
    audit(sim)
    sim.blocked.clear()
    assert client.request(command) == {'voters': list('cde')}
    only(sim, 'de')
    assert client.request(first, ['d', 'e']) == {'old': None, 'swapped': True}
    assert get(client, 'final', ['d', 'e']) == {'value': 'V19'}
    audit(sim)


CASES += [(f'config-partition-cas-{p}', lambda s, c, n=p: partition_cas(s, c, n)) for p in (0, 4, 12, 32)]
CASES += [(f'config-message-cut-{k}', lambda s, c, n=k: message_cut(s, c, n)) for k in range(4)]
CASES += [(f'config-resurrection-{n}', lambda s, c, node=n: resurrection(s, c, node)) for n in 'abc']
CASES += [('config-lagging-voter', lagging)]
