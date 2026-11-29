"""Distributed Replicated Key-Value Service using Raft with Joint Consensus."""
from copy import deepcopy


def is_voter(config, node_id):
    if not config:
        return False
    if isinstance(config[0], list):
        return (node_id in config[0]) or (node_id in config[1])
    return node_id in config


def check_quorum(config, ack_set):
    if not config:
        return False
    if isinstance(config[0], list):
        c_old, c_new = config[0], config[1]
        needed_old = (len(c_old) // 2) + 1
        needed_new = (len(c_new) // 2) + 1
        have_old = sum(1 for m in c_old if m in ack_set)
        have_new = sum(1 for m in c_new if m in ack_set)
        return (have_old >= needed_old) and (have_new >= needed_new)
    else:
        needed = (len(config) // 2) + 1
        have = sum(1 for m in config if m in ack_set)
        return have >= needed


def get_active_config(state):
    for entry in reversed(state.get('log', [])):
        if entry.get('type') == 'config_final':
            return entry['config']
        elif entry.get('type') == 'config_joint':
            return entry['config']
    return state.get('config')


def is_log_up_to_date(c_term, c_index, my_term, my_index):
    if c_term != my_term:
        return c_term > my_term
    return c_index >= my_index


def step(node_id, members, durable, volatile, event):
    state_changed = False
    if durable:
        state = deepcopy(durable)
    else:
        state = {
            'current_term': 0,
            'voted_for': None,
            'log': [],
            'commit_index': 0,
            'kv': {},
            'results': {},
            'config': sorted(event.get('initial_voters', members)),
        }
        state_changed = True

    memory = deepcopy(volatile) if volatile else {}
    effects = []
    replied_calls = set()

    def send_msg(target, body):
        effects.append({'type': 'send', 'target': target, 'body': body})

    def reply_call(cid, result):
        if cid and cid not in replied_calls:
            effects.append({'type': 'reply', 'call_id': cid, 'result': result})
            replied_calls.add(cid)

    def retry_call(cid):
        if cid:
            effects.append({'type': 'retry', 'call_id': cid})

    def create_append_entries(target):
        next_idx = memory['next_index'].get(target, len(state['log']) + 1)
        prev_idx = next_idx - 1
        if prev_idx == 0:
            prev_term = 0
        else:
            prev_term = state['log'][prev_idx - 1]['term']
        entries = state['log'][prev_idx:]
        return {
            'type': 'append_entries',
            'term': state['current_term'],
            'leader_id': node_id,
            'prev_log_index': prev_idx,
            'prev_log_term': prev_term,
            'entries': entries,
            'leader_commit': state['commit_index'],
        }

    def send_append_entries_to_all():
        for m in members:
            if m != node_id:
                send_msg(m, create_append_entries(m))

    def apply_committed(from_idx, to_idx):
        nonlocal state_changed
        for i in range(from_idx + 1, to_idx + 1):
            entry = state['log'][i - 1]
            etype = entry.get('type')
            cid = entry.get('call_id')
            if etype == 'app':
                req = entry['request']
                req_id = req['request_id']
                op = req['op']
                key = req.get('key')
                val = req.get('value')
                if op == 'get':
                    result = {'value': state['kv'].get(key)}
                elif req_id in state['results']:
                    result = state['results'][req_id]
                elif op == 'put':
                    old = state['kv'].get(key)
                    state['kv'][key] = val
                    result = {'old': old}
                    state['results'][req_id] = result
                elif op == 'cas':
                    old = state['kv'].get(key)
                    swapped = (old == req.get('expected'))
                    if swapped:
                        state['kv'][key] = val
                    result = {'old': old, 'swapped': swapped}
                    state['results'][req_id] = result

                for c in memory.get('pending_calls', {}).pop(req_id, []):
                    reply_call(c, result)
                if cid:
                    reply_call(cid, result)

            elif etype == 'config_joint':
                req_id = entry['request_id']
                target = entry['target']
                if memory.get('role') == 'leader':
                    has_final = any(e.get('type') == 'config_final' and e.get('request_id') == req_id for e in state['log'])
                    if not has_final:
                        final_entry = {
                            'term': state['current_term'],
                            'index': len(state['log']) + 1,
                            'type': 'config_final',
                            'config': target,
                            'request_id': req_id,
                            'call_id': cid,
                        }
                        state['log'].append(final_entry)
                        memory['match_index'][node_id] = len(state['log'])
                        state_changed = True
                        send_append_entries_to_all()

            elif etype == 'config_final':
                req_id = entry['request_id']
                target = entry['config']
                state['config'] = target
                result = {'voters': sorted(target)}
                state['results'][req_id] = result
                for c in memory.get('pending_calls', {}).pop(req_id, []):
                    reply_call(c, result)
                if cid:
                    reply_call(cid, result)
                if node_id not in target and memory.get('role') == 'leader':
                    memory['role'] = 'follower'
                    memory['leader_id'] = None

    def advance_commit_index():
        nonlocal state_changed
        if memory.get('role') != 'leader':
            return
        active_cfg = get_active_config(state)
        for N in range(len(state['log']), state['commit_index'], -1):
            if state['log'][N - 1]['term'] == state['current_term']:
                acked = {m for m in members if memory['match_index'].get(m, 0) >= N}
                if check_quorum(active_cfg, acked):
                    old_c = state['commit_index']
                    state['commit_index'] = N
                    state_changed = True
                    apply_committed(old_c, N)
                    send_append_entries_to_all()
                    break

    def become_leader():
        nonlocal state_changed
        memory['role'] = 'leader'
        memory['leader_id'] = node_id
        memory['ticks'] = 0
        last_idx = len(state['log'])
        memory['next_index'] = {m: last_idx + 1 for m in members}
        memory['match_index'] = {m: 0 for m in members}
        memory['match_index'][node_id] = last_idx
        noop_entry = {
            'term': state['current_term'],
            'index': len(state['log']) + 1,
            'type': 'noop',
        }
        state['log'].append(noop_entry)
        memory['match_index'][node_id] = len(state['log'])
        state_changed = True

        # Check uncommitted config_joint from previous terms:
        for e in state['log'][:state['commit_index']]:
            if e.get('type') == 'config_joint':
                r_id = e['request_id']
                t_gt = e['target']
                if not any(f.get('type') == 'config_final' and f.get('request_id') == r_id for f in state['log']):
                    f_entry = {
                        'term': state['current_term'],
                        'index': len(state['log']) + 1,
                        'type': 'config_final',
                        'config': t_gt,
                        'request_id': r_id,
                        'call_id': e.get('call_id')
                    }
                    state['log'].append(f_entry)
                    memory['match_index'][node_id] = len(state['log'])

        advance_commit_index()
        send_append_entries_to_all()

    def start_election():
        nonlocal state_changed
        memory['role'] = 'candidate'
        state['current_term'] += 1
        state['voted_for'] = node_id
        state_changed = True
        memory['ticks'] = 0
        memory['votes_received'] = [node_id]
        active_cfg = get_active_config(state)
        if check_quorum(active_cfg, memory['votes_received']):
            become_leader()
            return

        last_idx = len(state['log'])
        last_term = state['log'][-1]['term'] if last_idx > 0 else 0
        for m in members:
            if m != node_id:
                send_msg(m, {
                    'type': 'request_vote',
                    'term': state['current_term'],
                    'candidate_id': node_id,
                    'last_log_index': last_idx,
                    'last_log_term': last_term,
                })

    def handle_client_op(cid, req, from_forward=False):
        nonlocal state_changed
        req_id = req['request_id']
        op = req['op']

        if req_id in state['results']:
            reply_call(cid, state['results'][req_id])
            return

        if memory.get('role') != 'leader':
            ldr = memory.get('leader_id')
            if ldr and ldr != node_id and not from_forward:
                send_msg(ldr, {'type': 'forward', 'call_id': cid, 'request': req})
            else:
                retry_call(cid)
            return

        # We are leader
        if op == 'reconfigure':
            target = sorted(req['voters'])
            # Check if this reconfigure is already in log
            found = False
            for e in state['log']:
                if e.get('type') in ('config_joint', 'config_final') and e.get('request_id') == req_id:
                    found = True
                    break
            if found:
                memory.setdefault('pending_calls', {}).setdefault(req_id, []).append(cid)
            else:
                current_cfg = get_active_config(state)
                joint_cfg = [current_cfg, target]
                entry = {
                    'term': state['current_term'],
                    'index': len(state['log']) + 1,
                    'type': 'config_joint',
                    'config': joint_cfg,
                    'target': target,
                    'request_id': req_id,
                    'call_id': cid,
                }
                state['log'].append(entry)
                memory['match_index'][node_id] = len(state['log'])
                memory.setdefault('pending_calls', {}).setdefault(req_id, []).append(cid)
                state_changed = True
                advance_commit_index()
                send_append_entries_to_all()
        else: # get, put, cas
            if op != 'get' and any(e.get('type') == 'app' and e.get('request', {}).get('request_id') == req_id for e in state['log']):
                memory.setdefault('pending_calls', {}).setdefault(req_id, []).append(cid)
            else:
                entry = {
                    'term': state['current_term'],
                    'index': len(state['log']) + 1,
                    'type': 'app',
                    'request': req,
                    'call_id': cid,
                }
                state['log'].append(entry)
                memory['match_index'][node_id] = len(state['log'])
                memory.setdefault('pending_calls', {}).setdefault(req_id, []).append(cid)
                state_changed = True
                advance_commit_index()
                send_append_entries_to_all()

    # Event dispatch
    etype = event['type']

    if etype == 'boot':
        memory = {
            'role': 'follower',
            'leader_id': None,
            'ticks': 0,
            'election_ticks': event['election_ticks'],
            'heartbeat_ticks': event['heartbeat_ticks'],
            'votes_received': [],
            'next_index': {},
            'match_index': {},
            'pending_calls': {},
        }

    elif etype == 'tick':
        role = memory.get('role', 'follower')
        if role in ('follower', 'candidate'):
            active_cfg = get_active_config(state)
            if is_voter(active_cfg, node_id):
                memory['ticks'] = memory.get('ticks', 0) + 1
                if memory['ticks'] >= memory.get('election_ticks', 10):
                    start_election()
        elif role == 'leader':
            memory['ticks'] = memory.get('ticks', 0) + 1
            if memory['ticks'] >= memory.get('heartbeat_ticks', 2):
                memory['ticks'] = 0
                send_append_entries_to_all()

    elif etype == 'client':
        handle_client_op(event['call_id'], event['request'], from_forward=False)

    elif etype == 'message':
        body = event['body']
        source = event['source']
        mtype = body.get('type')

        if mtype == 'forward':
            handle_client_op(body['call_id'], body['request'], from_forward=True)

        elif mtype == 'request_vote':
            term = body['term']
            cand = body['candidate_id']
            cand_last_idx = body['last_log_index']
            cand_last_term = body['last_log_term']

            if term > state['current_term']:
                state['current_term'] = term
                state['voted_for'] = None
                memory['role'] = 'follower'
                memory['leader_id'] = None
                state_changed = True

            vote_granted = False
            if term == state['current_term']:
                if state['voted_for'] in (None, cand):
                    my_last_idx = len(state['log'])
                    my_last_term = state['log'][-1]['term'] if my_last_idx > 0 else 0
                    if is_log_up_to_date(cand_last_term, cand_last_idx, my_last_term, my_last_idx):
                        vote_granted = True
                        state['voted_for'] = cand
                        memory['ticks'] = 0
                        state_changed = True

            send_msg(source, {
                'type': 'vote_reply',
                'term': state['current_term'],
                'vote_granted': vote_granted,
            })

        elif mtype == 'vote_reply':
            term = body['term']
            granted = body['vote_granted']
            if term > state['current_term']:
                state['current_term'] = term
                state['voted_for'] = None
                memory['role'] = 'follower'
                memory['leader_id'] = None
                memory['ticks'] = 0
                state_changed = True
            elif memory.get('role') == 'candidate' and term == state['current_term'] and granted:
                if source not in memory.get('votes_received', []):
                    memory.setdefault('votes_received', []).append(source)
                active_cfg = get_active_config(state)
                if check_quorum(active_cfg, memory['votes_received']):
                    become_leader()

        elif mtype == 'append_entries':
            term = body['term']
            ldr = body['leader_id']
            prev_idx = body['prev_log_index']
            prev_term = body['prev_log_term']
            entries = body['entries']
            leader_commit = body['leader_commit']

            if term > state['current_term']:
                state['current_term'] = term
                state['voted_for'] = None
                memory['role'] = 'follower'
                memory['leader_id'] = ldr
                state_changed = True

            if term < state['current_term']:
                send_msg(source, {
                    'type': 'append_entries_reply',
                    'term': state['current_term'],
                    'success': False,
                    'match_index': len(state['log']),
                })
            else:
                if memory.get('role') != 'follower':
                    memory['role'] = 'follower'
                    state['voted_for'] = None
                    state_changed = True
                memory['leader_id'] = ldr
                memory['ticks'] = 0

                log_ok = False
                if prev_idx == 0:
                    log_ok = True
                elif prev_idx <= len(state['log']):
                    if state['log'][prev_idx - 1]['term'] == prev_term:
                        log_ok = True

                if not log_ok:
                    send_msg(source, {
                        'type': 'append_entries_reply',
                        'term': state['current_term'],
                        'success': False,
                        'match_index': min(len(state['log']), max(0, prev_idx - 1)),
                    })
                else:
                    for entry in entries:
                        idx = entry['index']
                        if idx <= len(state['log']):
                            if state['log'][idx - 1]['term'] != entry['term']:
                                state['log'] = state['log'][:idx - 1]
                                state['log'].append(entry)
                                state_changed = True
                        else:
                            state['log'].append(entry)
                            state_changed = True

                    if leader_commit > state['commit_index']:
                        new_c = min(leader_commit, len(state['log']))
                        if new_c > state['commit_index']:
                            old_c = state['commit_index']
                            state['commit_index'] = new_c
                            state_changed = True
                            apply_committed(old_c, new_c)

                    send_msg(source, {
                        'type': 'append_entries_reply',
                        'term': state['current_term'],
                        'success': True,
                        'match_index': prev_idx + len(entries),
                    })

        elif mtype == 'append_entries_reply':
            term = body['term']
            success = body['success']
            m_idx = body['match_index']

            if term > state['current_term']:
                state['current_term'] = term
                state['voted_for'] = None
                memory['role'] = 'follower'
                memory['leader_id'] = None
                memory['ticks'] = 0
                state_changed = True
            elif memory.get('role') == 'leader' and term == state['current_term']:
                if success:
                    if m_idx > memory['match_index'].get(source, 0):
                        memory['match_index'][source] = m_idx
                    memory['next_index'][source] = max(memory['next_index'].get(source, 1), m_idx + 1)
                    advance_commit_index()
                else:
                    new_next = max(1, min(memory['next_index'].get(source, 1) - 1, m_idx + 1))
                    memory['next_index'][source] = max(memory['match_index'].get(source, 0) + 1, new_next)
                    send_msg(source, create_append_entries(source))

    if state_changed:
        effects.insert(0, {'type': 'persist', 'state': deepcopy(state)})

    return {'volatile': memory, 'effects': effects}
