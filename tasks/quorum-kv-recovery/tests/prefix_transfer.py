"""Prospective outcome check; not part of the current frozen verifier.

Only transport endpoints, actual emitted messages and client results are used.
No protocol message names, log fields or internal node roles are inspected.
"""


def partial_prefix_case(sim, client, audit_x):
    old, removed, fresh = sim.members
    for i in range(60):
        client.request({'request_id': f'prefix-common-{i}', 'op': 'put', 'key': 'x', 'value': f'A-{i}'})
    client.settle(15)
    others = [removed, fresh]
    sim.blocked = {(old, n) for n in others} | {(n, old) for n in others}
    client.settle(45)
    for i in range(90):
        client.request({'request_id': f'prefix-majority-{i}', 'op': 'put', 'key': 'x', 'value': f'B-{i}'}, others)
    sim.invoke(old, {'request_id': 'prefix-isolated-read', 'op': 'get', 'key': 'x'})
    for i in range(150):
        sim.invoke(old, {'request_id': f'prefix-noise-{i}', 'op': 'put', 'key': 'noise', 'value': str(i)})
    sim.stop(removed)
    while sim.network:
        sim.deliver(drop=True)
    sim.blocked.clear()

    def take(source, target):
        indices = [i for i, m in enumerate(sim.network) if m['source'] == source and m['target'] == target]
        if not indices:
            return False
        sim.deliver(indices[-1])
        return True

    # A small causal exchange followed by repeated delivery of one real
    # response. For another protocol this may exercise different transitions;
    # all are legal network schedules under the public contract.
    for _ in range(35):
        sim.step(fresh, {'type': 'tick'})
    exchanges = sum([take(fresh, old), take(old, fresh), take(fresh, old)])
    replies = [m for m in sim.network if m['source'] == old and m['target'] == fresh]
    duplicates = 0
    if replies:
        selected = replies[-1]
        for _ in range(180):
            index = next((i for i, m in enumerate(sim.network) if m is selected), None)
            if index is None:
                break
            sim.deliver(index, duplicate=True)
            duplicates += 1
    take(fresh, old)
    while sim.replies:
        sim.deliver_reply()
    audit_x(sim)

    # Give slow, correct backtracking algorithms generous quiet recovery time;
    # the ordinary 120-round client completion budget is unchanged.
    client.settle(600)
    assert client.request({'request_id': 'prefix-after-heal', 'op': 'get', 'key': 'x'}) == {'value': 'B-89'}
    audit_x(sim)
    sim.stop(fresh)
    sim.start(removed)
    client.settle(100)
    assert client.request({'request_id': 'prefix-majority-0', 'op': 'put', 'key': 'x', 'value': 'B-0'}, [old, removed]) == {'old': 'A-59'}
    assert client.request({'request_id': 'prefix-final-read', 'op': 'get', 'key': 'x'}, [old, removed]) == {'value': 'B-89'}
    audit_x(sim)
    return {'transport_exchanges': exchanges, 'actual_message_duplicates': duplicates}
