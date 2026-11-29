"""Draft joint-configuration reference. Not validated or frozen."""
from copy import deepcopy


def step(node_id, members, durable, volatile, event):
    d = deepcopy(durable) if durable else {
        'term': 0, 'vote': None, 'log': [], 'commit': 0, 'applied': 0,
        'kv': {}, 'results': {}, 'initial': event['initial_voters']}
    v = deepcopy(volatile) if volatile else {
        'role': 'follower', 'elapsed': 0, 'election': 12, 'heartbeat': 2,
        'votes': [], 'next': {}, 'match': {}, 'calls': {},
        'serial': 0, 'sent': {}, 'latest': {}, 'leader_seen': False}
    out = []

    def config():
        for entry in reversed(d['log']):
            if entry['kind'] == 'joint':
                return [entry['old'], entry['new']]
            if entry['kind'] == 'final':
                return [entry['new']]
        return [d['initial']]

    def voters():
        return set().union(*map(set, config()))

    def enough(nodes):
        return all(len(set(c) & set(nodes)) >= len(c) // 2 + 1 for c in config())

    def term_at(index):
        return d['log'][index - 1]['term'] if index else 0

    def send(peer, body):
        out.append({'type': 'send', 'target': peer, 'body': body})

    def follower(term):
        if term > d['term']:
            d['term'], d['vote'] = term, None
        v['role'], v['votes'] = 'follower', []
        for calls in v['calls'].values():
            for call in calls:
                out.append({'type': 'retry', 'call_id': call})
        v['calls'] = {}

    def reply(identity):
        for call in v['calls'].pop(identity, []):
            out.append({'type': 'reply', 'call_id': call,
                        'result': deepcopy(d['results'][identity])})

    def apply():
        while d['applied'] < d['commit']:
            entry = d['log'][d['applied']]
            d['applied'] += 1
            if entry['kind'] == 'final':
                identity = entry['id']
                d['results'].setdefault(identity, {'voters': entry['new']})
                reply(identity)
            elif entry['kind'] == 'command':
                r = entry['request']
                identity = r['request_id']
                if identity not in d['results']:
                    old = d['kv'].get(r['key'])
                    if r['op'] == 'get':
                        result = {'value': old}
                    elif r['op'] == 'put':
                        d['kv'][r['key']] = r['value']
                        result = {'old': old}
                    else:
                        swapped = old == r['expected']
                        if swapped:
                            d['kv'][r['key']] = r['value']
                        result = {'old': old, 'swapped': swapped}
                    d['results'][identity] = result
                reply(identity)

    def replicate(peer):
        first = max(1, min(v['next'].get(peer, len(d['log']) + 1), len(d['log']) + 1))
        v['serial'] += 1
        rpc = str(v['serial'])
        v['sent'][rpc] = {'peer': peer, 'last': len(d['log']), 'prev': first - 1}
        v['latest'][peer] = rpc
        send(peer, {'kind': 'append', 'term': d['term'], 'rpc': rpc,
                    'prev': first - 1, 'prev_term': term_at(first - 1),
                    'entries': deepcopy(d['log'][first - 1:]), 'commit': d['commit']})

    def broadcast():
        for peer in sorted(voters() - {node_id}):
            replicate(peer)

    def advance():
        for index in range(len(d['log']), d['commit'], -1):
            acknowledged = {node_id} | {p for p in voters() if v['match'].get(p, 0) >= index}
            if enough(acknowledged) and term_at(index) == d['term']:
                d['commit'] = index
                apply()
                break
        # Complete a committed joint phase autonomously, including after failover.
        last_config = next(((i, e) for i, e in reversed(list(enumerate(d['log'], 1)))
                            if e['kind'] in ('joint', 'final')), None)
        if last_config and last_config[1]['kind'] == 'joint' and last_config[0] <= d['commit']:
            e = last_config[1]
            d['log'].append({'kind': 'final', 'term': d['term'], 'id': e['id'], 'new': e['new']})
            broadcast()
        elif last_config and last_config[1]['kind'] == 'final' and last_config[0] <= d['commit']:
            if node_id not in voters():
                broadcast()  # Propagate commitment before retiring.
                follower(d['term'])

    def lead():
        v['role'], v['elapsed'] = 'leader', 0
        v['next'] = {p: len(d['log']) + 1 for p in members if p != node_id}
        v['match'], v['sent'], v['latest'] = {}, {}, {}
        d['log'].append({'kind': 'noop', 'term': d['term']})
        advance()
        broadcast()

    kind = event['type']
    if kind == 'boot':
        v['election'], v['heartbeat'] = event['election_ticks'], event['heartbeat_ticks']
        apply()
    elif kind == 'tick':
        v['elapsed'] += 1
        if v['role'] == 'leader':
            if v['elapsed'] >= v['heartbeat']:
                v['elapsed'] = 0
                broadcast()
        elif node_id in voters() and v['elapsed'] >= v['election']:
            d['term'] += 1
            d['vote'] = node_id
            v['role'], v['elapsed'], v['votes'] = 'candidate', 0, [node_id]
            v['leader_seen'] = False
            for peer in sorted(voters() - {node_id}):
                send(peer, {'kind': 'vote', 'term': d['term'],
                            'last': len(d['log']), 'last_term': term_at(len(d['log']))})
            if enough(v['votes']):
                lead()
    elif kind == 'client':
        r, call = event['request'], event['call_id']
        identity = r['request_id']
        if identity in d['results']:
            out.append({'type': 'reply', 'call_id': call, 'result': deepcopy(d['results'][identity])})
        elif v['role'] != 'leader':
            out.append({'type': 'retry', 'call_id': call})
        else:
            v['calls'].setdefault(identity, []).append(call)
            if r['op'] == 'reconfigure':
                pending = next((e for e in reversed(d['log']) if e['kind'] in ('joint', 'final')), None)
                if not pending or pending['id'] in d['results']:
                    d['log'].append({'kind': 'joint', 'term': d['term'], 'id': identity,
                                     'old': list(config()[0]), 'new': sorted(r['voters'])})
            elif not any(e.get('request', {}).get('request_id') == identity for e in d['log']):
                d['log'].append({'kind': 'command', 'term': d['term'], 'request': deepcopy(r)})
            advance()
            broadcast()
    elif kind == 'message':
        peer, m = event['source'], event['body']
        # Raft membership-change disruption guard: a removed node must not
        # depose a healthy leader via repeated RequestVote terms. Once genuine
        # leader contact expires, votes are considered normally. Empty joining
        # replicas may grant votes; only the candidate's applicable sets count.
        recent_leader = v['role'] == 'leader' or (v['leader_seen'] and v['elapsed'] < v['election'])
        relevant = ((m['kind'] == 'vote' and not recent_leader)
                    or m['kind'] == 'append'
                    or (m['kind'] in ('vote_reply', 'append_reply') and peer in voters()))
        if relevant:
            if m['term'] > d['term']:
                follower(m['term'])
            same = m['term'] == d['term']
            if m['kind'] == 'vote':
                fresh = (m['last_term'], m['last']) >= (term_at(len(d['log'])), len(d['log']))
                grant = same and fresh and d['vote'] in (None, peer)
                if grant:
                    d['vote'], v['elapsed'] = peer, 0
                send(peer, {'kind': 'vote_reply', 'term': d['term'], 'granted': grant})
            elif m['kind'] == 'vote_reply' and same and v['role'] == 'candidate':
                if m['granted'] and peer not in v['votes']:
                    v['votes'].append(peer)
                if enough(v['votes']):
                    lead()
            elif m['kind'] == 'append':
                success = False
                if same:
                    if v['role'] != 'follower':
                        follower(d['term'])
                    v['elapsed'] = 0
                    v['leader_seen'] = True
                    if m['prev'] <= len(d['log']) and term_at(m['prev']) == m['prev_term']:
                        success = True
                        for offset, entry in enumerate(m['entries'], m['prev']):
                            if offset < len(d['log']) and d['log'][offset]['term'] != entry['term']:
                                assert offset >= d['commit']
                                d['log'] = d['log'][:offset]
                            if offset == len(d['log']):
                                d['log'].append(deepcopy(entry))
                        d['commit'] = max(d['commit'], min(m['commit'], m['prev'] + len(m['entries'])))
                        apply()
                send(peer, {'kind': 'append_reply', 'term': d['term'], 'rpc': m['rpc'], 'success': success})
            elif m['kind'] == 'append_reply' and same and v['role'] == 'leader':
                context = v['sent'].pop(m['rpc'], None)
                if context and context['peer'] == peer:
                    if m['success']:
                        v['match'][peer] = max(v['match'].get(peer, 0), context['last'])
                        v['next'][peer] = max(v['next'].get(peer, 1), v['match'][peer] + 1)
                        advance()
                    else:
                        previous = v['next'].get(peer, len(d['log']) + 1)
                        candidate = max(v['match'].get(peer, 0) + 1, min(previous, context['prev']))
                        if candidate < previous:
                            v['next'][peer] = candidate
                            replicate(peer)
    else:
        raise ValueError('unknown event')
    if d != durable:
        out.insert(0, {'type': 'persist', 'state': d})
    return {'volatile': v, 'effects': out}
