"""New-majority progress when one survivor did not learn the latest change."""


def block(sim, node):
    sim.blocked = {(a, node) for a in sim.members if a != node} | {(node, a) for a in sim.members if a != node}
    sim.record('partition-endpoint', node=node)


def recover(sim, survivors):
    for node in list(sim.workers):
        if node not in survivors:
            sim.stop(node)
    while sim.network:
        sim.deliver(drop=True)
    sim.blocked.clear()
    sim.record('stable-majority-recovery', survivors=list(survivors))


def change(client, identity, voters, targets):
    request = {'request_id': identity, 'op': 'reconfigure', 'voters': list(voters)}
    assert client.request(request, list(targets)) == {'voters': sorted(voters)}
    return request


def uninformed_new(sim, client):
    assert client.request({'request_id': 'baseline', 'op': 'put', 'key': 'x', 'value': 'A'}) == {'old': None}
    block(sim, 'e')
    command = change(client, 'replace', 'cde', 'abcd')
    recover(sim, 'de')
    assert client.request({'request_id': 'after', 'op': 'get', 'key': 'x'}, list('de')) == {'value': 'A'}
    assert client.request(command, list('de')) == {'voters': list('cde')}


def uninformed_rejoin(sim, client):
    original = {'request_id': 'baseline', 'op': 'put', 'key': 'x', 'value': 'A'}
    assert client.request(original) == {'old': None}
    first = change(client, 'first-change', 'cde', 'abcde')
    client.settle(20)
    recover(sim, 'de')
    assert client.request({'request_id': 'later', 'op': 'put', 'key': 'x', 'value': 'B'}, list('de')) == {'old': 'A'}
    sim.start('a')
    sim.start('b')
    block(sim, 'b')
    # Current d/e and target a/d majorities are available; b can stay unaware.
    second = change(client, 'second-change', 'abd', 'ade')
    recover(sim, 'ab')
    assert client.request({'request_id': 'after', 'op': 'get', 'key': 'x'}, list('ab')) == {'value': 'B'}
    assert client.request(second, list('ab')) == {'voters': list('abd')}
    assert client.request(first, list('ab')) == {'voters': list('cde')}
    assert client.request(original, list('ab')) == {'old': None}


CASES = [('config-uninformed-new-voter', uninformed_new),
         ('config-uninformed-rejoining-voter', uninformed_rejoin)]
