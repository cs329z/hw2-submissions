"""Distributed replicated key-value service adhering to the Raft consensus protocol.

Supports linearizable KV operations (get, put, cas), online voting reconfiguration
with joint consensus, and at-most-once deduplication across crashes and leader transitions.
"""
from copy import deepcopy


def get_config_at_index(log, index, initial_voters):
    for entry in reversed(log[:index]):
        op = entry.get('op')
        if op == 'config':
            return {'type': 'simple', 'voters': list(entry['voters'])}
        elif op == 'joint':
            return {'type': 'joint', 'old': list(entry['old_voters']), 'new': list(entry['new_voters'])}
    return {'type': 'simple', 'voters': list(initial_voters)}


def get_active_config(log, initial_voters):
    return get_config_at_index(log, len(log), initial_voters)


def is_quorum(nodes, config):
    if config['type'] == 'simple':
        voters = set(config['voters'])
        return len(nodes & voters) > len(voters) // 2
    elif config['type'] == 'joint':
        old_voters = set(config['old'])
        new_voters = set(config['new'])
        old_ok = len(nodes & old_voters) > len(old_voters) // 2
        new_ok = len(nodes & new_voters) > len(new_voters) // 2
        return old_ok and new_ok
    return False


def is_voter(node_id, config):
    if config['type'] == 'simple':
        return node_id in config['voters']
    elif config['type'] == 'joint':
        return (node_id in config['old']) or (node_id in config['new'])
    return False


def step(node_id, members, durable, volatile, event):
    # Persistent state
    if not durable:
        init_voters = sorted(event.get('initial_voters', members))
        state = {
            'current_term': 0,
            'voted_for': None,
            'log': [],
            'kv': {},
            'results': {},
            'last_applied': 0,
            'initial_voters': init_voters
        }
        initial_persist = True
    else:
        state = deepcopy(durable)
        initial_persist = False

    # In-memory volatile state
    mem = deepcopy(volatile) if volatile else {}
    if not mem:
        mem = {
            'role': 'follower',
            'leader_id': None,
            'election_ticks': event.get('election_ticks', 10),
            'heartbeat_ticks': event.get('heartbeat_ticks', 2),
            'ticks_since_heartbeat': 0,
            'commit_index': state['last_applied'],
            'next_index': {},
            'match_index': {},
            'pending_calls': {},
            'votes_received': []
        }

    effects = []

    def make_persist_if_needed():
        nonlocal initial_persist
        if initial_persist or state != durable:
            return [{'type': 'persist', 'state': deepcopy(state)}]
        return []

    def send_msg(target, body):
        if target != node_id and target in members:
            effects.append({'type': 'send', 'target': target, 'body': body})

    def send_append_entries_to(target):
        p_index = mem['next_index'].get(target, len(state['log']) + 1) - 1
        p_term = state['log'][p_index - 1]['term'] if p_index > 0 else 0
        entries = state['log'][p_index:]
        body = {
            'type': 'append_entries',
            'term': state['current_term'],
            'leader_id': node_id,
            'prev_log_index': p_index,
            'prev_log_term': p_term,
            'entries': entries,
            'leader_commit': mem['commit_index']
        }
        send_msg(target, body)

    def send_append_entries_all():
        for m in members:
            if m != node_id:
                send_append_entries_to(m)

    def become_leader():
        mem['role'] = 'leader'
        mem['leader_id'] = node_id
        mem['ticks_since_heartbeat'] = 0
        mem['next_index'] = {m: len(state['log']) + 1 for m in members}
        mem['match_index'] = {m: 0 for m in members}
        mem['match_index'][node_id] = len(state['log'])

        # Append no-op entry in current term
        noop_entry = {
            'term': state['current_term'],
            'index': len(state['log']) + 1,
            'op': 'noop'
        }
        state['log'].append(noop_entry)
        mem['match_index'][node_id] = len(state['log'])

        # Check if single node or immediately committed
        curr_cfg = get_active_config(state['log'], state['initial_voters'])
        replicated = {m for m in members if mem['match_index'].get(m, 0) >= len(state['log'])}
        if is_quorum(replicated, curr_cfg):
            advance_commit_index(len(state['log']))

        send_append_entries_all()

    def advance_commit_index(new_commit):
        if new_commit <= mem['commit_index']:
            return
        mem['commit_index'] = new_commit
        apply_entries()

    def apply_entries():
        while state['last_applied'] < mem['commit_index']:
            state['last_applied'] += 1
            idx = state['last_applied']
            entry = state['log'][idx - 1]
            op = entry.get('op')
            req_id = entry.get('request_id')
            result = None

            if op == 'put':
                prev = state['kv'].get(entry['key'])
                state['kv'][entry['key']] = entry['value']
                result = {'old': prev}
                if req_id:
                    state['results'][req_id] = result
            elif op == 'cas':
                prev = state['kv'].get(entry['key'])
                swapped = (prev == entry['expected'])
                if swapped:
                    state['kv'][entry['key']] = entry['value']
                result = {'old': prev, 'swapped': swapped}
                if req_id:
                    state['results'][req_id] = result
            elif op == 'get':
                result = {'value': state['kv'].get(entry['key'])}
            elif op == 'joint':
                # Joint entry committed. Propose final entry if leader!
                if mem['role'] == 'leader':
                    final_entry = {
                        'term': state['current_term'],
                        'index': len(state['log']) + 1,
                        'op': 'config',
                        'voters': entry['new_voters'],
                        'request_id': req_id
                    }
                    state['log'].append(final_entry)
                    mem['match_index'][node_id] = len(state['log'])
                    cfg_final = {'type': 'simple', 'voters': entry['new_voters']}
                    replicated = {m for m in members if mem['match_index'].get(m, 0) >= len(state['log'])}
                    if is_quorum(replicated, cfg_final):
                        advance_commit_index(len(state['log']))
                    send_append_entries_all()
            elif op == 'config':
                result = {'voters': sorted(entry['voters'])}
                if req_id:
                    state['results'][req_id] = result
                # If leader and not in new voters, step down after replying
                if mem['role'] == 'leader' and node_id not in entry['voters']:
                    mem['role'] = 'follower'
                    mem['leader_id'] = None

            # Reply to any waiting calls
            if mem['role'] == 'leader' or op in ('put', 'cas', 'config'):
                waiting_calls = []
                if 'call_ids' in entry:
                    waiting_calls.extend(entry['call_ids'])
                if req_id and req_id in mem['pending_calls']:
                    waiting_calls.extend(mem['pending_calls'].pop(req_id))
                for cid in waiting_calls:
                    if result is not None:
                        effects.append({'type': 'reply', 'call_id': cid, 'result': result})

    def start_election():
        cfg = get_active_config(state['log'], state['initial_voters'])
        mem['role'] = 'candidate'
        state['current_term'] += 1
        state['voted_for'] = node_id
        mem['votes_received'] = [node_id]
        mem['ticks_since_heartbeat'] = 0

        if is_quorum(set(mem['votes_received']), cfg):
            become_leader()
        else:
            last_idx = len(state['log'])
            last_term = state['log'][-1]['term'] if last_idx > 0 else 0
            for m in members:
                if m != node_id and is_voter(m, cfg):
                    send_msg(m, {
                        'type': 'request_vote',
                        'term': state['current_term'],
                        'candidate_id': node_id,
                        'last_log_index': last_idx,
                        'last_log_term': last_term
                    })

    def handle_client_req(call_id, request):
        req_id = request.get('request_id')
        op = request['op']

        # Historical completed deduplication
        if op != 'get' and req_id in state['results']:
            effects.append({'type': 'reply', 'call_id': call_id, 'result': state['results'][req_id]})
            return

        if mem['role'] != 'leader':
            if mem['leader_id'] and mem['leader_id'] != node_id and mem['leader_id'] in members:
                send_msg(mem['leader_id'], {'type': 'client_forward', 'call_id': call_id, 'request': request})
            else:
                effects.append({'type': 'retry', 'call_id': call_id})
            return

        # Leader handling
        if op == 'get':
            if (state['log'] and state['log'][-1].get('op') == 'get' and
                    state['log'][-1].get('key') == request['key'] and
                    state['log'][-1]['index'] > mem['commit_index']):
                state['log'][-1].setdefault('call_ids', []).append(call_id)
                send_append_entries_all()
                return

            entry = {
                'term': state['current_term'],
                'index': len(state['log']) + 1,
                'op': 'get',
                'key': request['key'],
                'request_id': req_id,
                'call_ids': [call_id]
            }
            state['log'].append(entry)
            mem['match_index'][node_id] = len(state['log'])
            cfg = get_active_config(state['log'], state['initial_voters'])
            replicated = {m for m in members if mem['match_index'].get(m, 0) >= len(state['log'])}
            if is_quorum(replicated, cfg):
                advance_commit_index(len(state['log']))
            send_append_entries_all()

        elif op in ('put', 'cas'):
            for entry in reversed(state['log']):
                if entry.get('request_id') == req_id:
                    mem['pending_calls'].setdefault(req_id, []).append(call_id)
                    send_append_entries_all()
                    return

            entry = {
                'term': state['current_term'],
                'index': len(state['log']) + 1,
                'op': op,
                'key': request['key'],
                'request_id': req_id,
                'call_ids': [call_id]
            }
            if op == 'put':
                entry['value'] = request['value']
            else:
                entry['expected'] = request['expected']
                entry['value'] = request['value']

            state['log'].append(entry)
            mem['match_index'][node_id] = len(state['log'])
            mem['pending_calls'].setdefault(req_id, []).append(call_id)

            cfg = get_active_config(state['log'], state['initial_voters'])
            replicated = {m for m in members if mem['match_index'].get(m, 0) >= len(state['log'])}
            if is_quorum(replicated, cfg):
                advance_commit_index(len(state['log']))
            send_append_entries_all()

        elif op == 'reconfigure':
            for entry in reversed(state['log']):
                if entry.get('request_id') == req_id:
                    mem['pending_calls'].setdefault(req_id, []).append(call_id)
                    send_append_entries_all()
                    return

            new_voters = sorted(request['voters'])
            curr_cfg = get_active_config(state['log'], state['initial_voters'])
            curr_voters = sorted(curr_cfg['voters'] if curr_cfg['type'] == 'simple' else curr_cfg['new'])

            mem['pending_calls'].setdefault(req_id, []).append(call_id)

            if new_voters == curr_voters:
                entry = {
                    'term': state['current_term'],
                    'index': len(state['log']) + 1,
                    'op': 'config',
                    'voters': new_voters,
                    'request_id': req_id,
                    'call_ids': [call_id]
                }
                state['log'].append(entry)
                mem['match_index'][node_id] = len(state['log'])
                replicated = {m for m in members if mem['match_index'].get(m, 0) >= len(state['log'])}
                if is_quorum(replicated, curr_cfg):
                    advance_commit_index(len(state['log']))
            else:
                entry = {
                    'term': state['current_term'],
                    'index': len(state['log']) + 1,
                    'op': 'joint',
                    'old_voters': curr_voters,
                    'new_voters': new_voters,
                    'request_id': req_id,
                    'call_ids': [call_id]
                }
                state['log'].append(entry)
                mem['match_index'][node_id] = len(state['log'])
                replicated = {m for m in members if mem['match_index'].get(m, 0) >= len(state['log'])}
                joint_cfg = {'type': 'joint', 'old': curr_voters, 'new': new_voters}
                if is_quorum(replicated, joint_cfg):
                    advance_commit_index(len(state['log']))

            send_append_entries_all()

    # Event handlers
    ev_type = event['type']

    if ev_type == 'boot':
        mem['election_ticks'] = event['election_ticks']
        mem['heartbeat_ticks'] = event['heartbeat_ticks']
        mem['ticks_since_heartbeat'] = 0
        mem['commit_index'] = state['last_applied']

    elif ev_type == 'tick':
        mem['ticks_since_heartbeat'] += 1
        cfg = get_active_config(state['log'], state['initial_voters'])

        if mem['role'] == 'leader':
            if mem['ticks_since_heartbeat'] >= mem['heartbeat_ticks']:
                mem['ticks_since_heartbeat'] = 0
                send_append_entries_all()
        else:
            if mem['ticks_since_heartbeat'] >= mem['election_ticks']:
                mem['ticks_since_heartbeat'] = 0
                if is_voter(node_id, cfg):
                    start_election()

    elif ev_type == 'message':
        body = event['body']
        source = event['source']
        msg_type = body.get('type')
        msg_term = body.get('term', 0)

        # Standard Raft term update
        if msg_term > state['current_term']:
            state['current_term'] = msg_term
            mem['role'] = 'follower'
            state['voted_for'] = None
            mem['leader_id'] = None
            mem['ticks_since_heartbeat'] = 0

        cfg = get_active_config(state['log'], state['initial_voters'])

        if msg_type == 'request_vote':
            cand_term = body['term']
            cand_idx = body['last_log_index']
            cand_lterm = body['last_log_term']
            my_last_idx = len(state['log'])
            my_last_term = state['log'][-1]['term'] if my_last_idx > 0 else 0

            up_to_date = (cand_lterm > my_last_term or
                          (cand_lterm == my_last_term and cand_idx >= my_last_idx))
            can_vote = (state['voted_for'] is None or state['voted_for'] == body['candidate_id'])
            granted = (cand_term == state['current_term'] and can_vote and up_to_date and is_voter(body['candidate_id'], cfg))

            if granted:
                state['voted_for'] = body['candidate_id']
                mem['ticks_since_heartbeat'] = 0

            send_msg(source, {'type': 'request_vote_reply', 'term': state['current_term'], 'vote_granted': granted})

        elif msg_type == 'request_vote_reply':
            if mem['role'] == 'candidate' and body['term'] == state['current_term'] and body['vote_granted']:
                if source not in mem['votes_received']:
                    mem['votes_received'].append(source)
                if is_quorum(set(mem['votes_received']), cfg):
                    become_leader()

        elif msg_type == 'append_entries':
            if msg_term < state['current_term']:
                send_msg(source, {'type': 'append_entries_reply', 'term': state['current_term'], 'success': False, 'match_index': 0})
            else:
                mem['leader_id'] = body['leader_id']
                mem['role'] = 'follower'
                mem['ticks_since_heartbeat'] = 0

                p_index = body['prev_log_index']
                p_term = body['prev_log_term']

                log_ok = False
                if p_index == 0:
                    log_ok = True
                elif p_index <= len(state['log']):
                    if state['log'][p_index - 1]['term'] == p_term:
                        log_ok = True

                if not log_ok:
                    hint = min(len(state['log']), p_index - 1)
                    send_msg(source, {'type': 'append_entries_reply', 'term': state['current_term'], 'success': False, 'match_index': hint})
                else:
                    idx = p_index
                    for entry in body['entries']:
                        idx += 1
                        if idx <= len(state['log']):
                            if state['log'][idx - 1]['term'] != entry['term']:
                                state['log'] = state['log'][:idx - 1]
                                state['log'].append(entry)
                        else:
                            state['log'].append(entry)

                    if body['leader_commit'] > mem['commit_index']:
                        advance_commit_index(min(body['leader_commit'], len(state['log'])))

                    send_msg(source, {'type': 'append_entries_reply', 'term': state['current_term'], 'success': True, 'match_index': len(state['log'])})

        elif msg_type == 'append_entries_reply':
            if msg_term == state['current_term'] and mem['role'] == 'leader':
                if not body['success']:
                    hint = body.get('match_index', 0)
                    mem['next_index'][source] = max(mem['match_index'].get(source, 0) + 1, min(mem['next_index'].get(source, 1) - 1, hint + 1))
                    send_append_entries_to(source)
                else:
                    mem['match_index'][source] = max(mem['match_index'].get(source, 0), body['match_index'])
                    mem['next_index'][source] = mem['match_index'][source] + 1

                    # Check if commit_index can advance
                    new_commit = mem['commit_index']
                    for N in range(mem['commit_index'] + 1, len(state['log']) + 1):
                        entry = state['log'][N - 1]
                        if entry['term'] != state['current_term']:
                            continue
                        cfg_at_N = get_config_at_index(state['log'], N, state['initial_voters'])
                        replicated = {m for m in members if mem['match_index'].get(m, 0) >= N}
                        if is_quorum(replicated, cfg_at_N):
                            new_commit = N

                    if new_commit > mem['commit_index']:
                        advance_commit_index(new_commit)

        elif msg_type == 'client_forward':
            if mem['role'] == 'leader':
                handle_client_req(body['call_id'], body['request'])

    elif ev_type == 'client':
        handle_client_req(event['call_id'], event['request'])

    # Prepend persist effect if state changed
    persist_effects = make_persist_if_needed()
    all_effects = persist_effects + effects

    return {'volatile': mem, 'effects': all_effects}
