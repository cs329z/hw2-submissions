from reconfiguration import put, only, get, audit

def partition_cas(sim, client, prefix, oldside):
    put(client, 'baseline', '0')
    command = {'request_id': 'partition-change', 'op': 'reconfigure', 'voters': list('cde')}
    for node in sim.members:
        sim.invoke(node, command)
    for _ in range(prefix):
        if sim.network:
            sim.deliver()
    newside = set(sim.members) - set(oldside)
    sim.blocked = {(a, b) for a in oldside for b in newside} | {(b, a) for a in oldside for b in newside}
    commands = [{'request_id': f'contender-{i}', 'op': 'cas', 'key': 'x',
                 'expected': '0', 'value': str(i)} for i in (1, 2)]
    for i in range(35):
        for node in oldside:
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

