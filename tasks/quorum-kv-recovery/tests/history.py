"""Independent sequential KV specification and bounded history search.

No submitted protocol, Raft state, message body or oracle is imported here.
Budget exhaustion is an infrastructure error, never an invalid-history verdict.
"""

from dataclasses import dataclass


class CheckBudgetExceeded(RuntimeError):
    pass


def check_request(request):
    assert type(request) is dict
    op = request.get('op')
    if op == 'reconfigure':
        assert set(request) == {'request_id', 'op', 'voters'}
        assert type(request['request_id']) is str and request['request_id']
        voters = request['voters']
        assert type(voters) is list and len(voters) in (3, 5)
        assert all(type(n) is str and n for n in voters) and len(set(voters)) == len(voters)
        return
    fields = {'request_id', 'op', 'key'}
    if op == 'put':
        fields |= {'value'}
    elif op == 'cas':
        fields |= {'expected', 'value'}
    else:
        assert op == 'get', request
    assert set(request) == fields, request
    for key in fields - {'expected'}:
        assert type(request[key]) is str and request[key], request
    if op == 'cas':
        assert request['expected'] is None or (type(request['expected']) is str and request['expected'])


def valid_result(request, result):
    if type(result) is not dict:
        return False
    op = request['op']
    if op == 'reconfigure':
        return result == {'voters': sorted(request['voters'])}
    fields = {'value'} if op == 'get' else {'old'}
    if op == 'cas':
        fields |= {'swapped'}
    if set(result) != fields:
        return False
    value = result['value' if op == 'get' else 'old']
    if value is not None and not (type(value) is str and value):
        return False
    return op != 'cas' or type(result['swapped']) is bool


def sequential(state, request):
    state = dict(state)
    if request['op'] == 'reconfigure':
        return state, {'voters': sorted(request['voters'])}
    old = state.get(request['key'])
    op = request['op']
    if op == 'get':
        return state, {'value': old}
    if op == 'put':
        state[request['key']] = request['value']
        return state, {'old': old}
    swapped = old == request['expected']
    if swapped:
        state[request['key']] = request['value']
    return state, {'old': old, 'swapped': swapped}


@dataclass
class Verdict:
    linearizable: bool
    witness: list[str]
    explored_states: int


def check(history, *, initial=None, max_states=200_000):
    """Rows: request, invoke (int), complete (int|None), result (dict|None)."""
    rows = []
    identities = set()
    for row in history:
        check_request(row['request'])
        identity = row['request']['request_id']
        assert identity not in identities, 'normalize write retries before checking'
        identities.add(identity)
        assert type(row['invoke']) is int and row['invoke'] >= 0
        end = row['complete']
        assert end is None or (type(end) is int and end > row['invoke'])
        if end is not None and not valid_result(row['request'], row['result']):
            return Verdict(False, [], 0)
        # An unobserved read has no effects and no outgoing real-time edge.
        if end is None and row['request']['op'] == 'get':
            continue
        rows.append(row)
    required = sum(1 << i for i, row in enumerate(rows) if row['complete'] is not None)
    predecessors = []
    for row in rows:
        predecessors.append(sum(1 << j for j, earlier in enumerate(rows)
                                if earlier['complete'] is not None and earlier['complete'] < row['invoke']))
    visited = set()
    explored = 0

    def search(mask, state, order):
        nonlocal explored
        if mask & required == required:
            return order
        key = (mask, tuple(sorted(state.items())))
        if key in visited:
            return None
        visited.add(key)
        explored += 1
        if explored > max_states:
            raise CheckBudgetExceeded(f'history search exceeded {max_states} states')
        for i, row in enumerate(rows):
            bit = 1 << i
            if mask & bit or predecessors[i] & ~mask:
                continue
            next_state, result = sequential(state, row['request'])
            if row['complete'] is not None and result != row['result']:
                continue
            found = search(mask | bit, next_state, order + [row['request']['request_id']])
            if found is not None:
                return found
        return None

    witness = search(0, dict(initial or {}), [])
    return Verdict(witness is not None, witness or [], explored)
