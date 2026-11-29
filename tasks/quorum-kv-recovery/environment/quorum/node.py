"""Runnable local KV service. Implement the distributed service contract here."""
from copy import deepcopy


def step(node_id, members, durable, volatile, event):
    state = deepcopy(durable) if durable else {'kv': {}, 'results': {}}
    memory = deepcopy(volatile)
    effects = []
    if event['type'] == 'boot':
        memory = {'election_ticks': event['election_ticks'],
                  'heartbeat_ticks': event['heartbeat_ticks'], 'ticks': 0}
    elif event['type'] == 'tick':
        memory['ticks'] = memory.get('ticks', 0) + 1
    elif event['type'] == 'client':
        request = event['request']
        identity = request['request_id']
        operation = request['op']
        previous = state['kv'].get(request.get('key'))
        if operation == 'get':
            result = {'value': previous}
        elif identity in state['results']:
            result = state['results'][identity]
        else:
            if operation == 'reconfigure':
                state['voters'] = sorted(request['voters'])
                result = {'voters': state['voters']}
            elif operation == 'put':
                state['kv'][request['key']] = request['value']
                result = {'old': previous}
            else:
                swapped = previous == request['expected']
                if swapped:
                    state['kv'][request['key']] = request['value']
                result = {'old': previous, 'swapped': swapped}
            state['results'][identity] = result
        if state != durable:
            effects.append({'type': 'persist', 'state': state})
        effects.append({'type': 'reply', 'call_id': event['call_id'], 'result': result})
    # Peer messages have no effect in this local-only starting implementation.
    return {'volatile': memory, 'effects': effects}
