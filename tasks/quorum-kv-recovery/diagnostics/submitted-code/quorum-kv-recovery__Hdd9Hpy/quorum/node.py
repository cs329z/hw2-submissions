"""Replicated key-value and configuration service satisfying the distributed contract."""
from copy import deepcopy


def get_active_config(state):
    """Returns the latest active configuration from log, or base_voters."""
    for entry in reversed(state.get('log', [])):
        cmd = entry.get('command', {})
        op = cmd.get('op')
        if op == 'config_joint':
            return {'voters': cmd['old_voters'], 'joint': cmd['new_voters']}
        elif op == 'config_final':
            return {'voters': cmd['voters'], 'joint': None}
    return {'voters': state.get('base_voters', []), 'joint': None}


def is_voter(node_id, config):
    return node_id in config['voters'] or (config.get('joint') and node_id in config['joint'])


def has_quorum(nodes_set, config):
    voters = config['voters']
    joint = config.get('joint')
    voters_ok = len([v for v in voters if v in nodes_set]) > len(voters) // 2
    if joint is None:
        return voters_ok
    joint_ok = len([v for v in joint if v in nodes_set]) > len(joint) // 2
    return voters_ok and joint_ok


def get_last_log_info(state):
    log = state.get('log', [])
    if log:
        return log[-1]['index'], log[-1]['term']
    return 0, 0


def send_append_entries(node_id, target, state, memory, effects):
    next_idx = memory['next_index'].get(target, len(state['log']) + 1)
    prev_idx = next_idx - 1
    prev_term = state['log'][prev_idx - 1]['term'] if prev_idx > 0 else 0
    entries = state['log'][prev_idx:]
    effects.append({
        'type': 'send',
        'target': target,
        'body': {
            'type': 'append_entries',
            'term': state['term'],
            'leader_id': node_id,
            'prev_log_index': prev_idx,
            'prev_log_term': prev_term,
            'entries': entries,
            'leader_commit': state['commit_index']
        }
    })


def broadcast_append_entries(node_id, members, state, memory, effects):
    for m in members:
        if m != node_id:
            send_append_entries(node_id, m, state, memory, effects)


def apply_entries(node_id, state, memory, effects):
    while state['commit_index'] > state['last_applied']:
        state['last_applied'] += 1
        entry = state['log'][state['last_applied'] - 1]
        cmd = entry.get('command', {})
        op = cmd.get('op')
        identity = cmd.get('request_id')

        result = None
        if op == 'noop':
            pass
        elif op == 'get':
            result = {'value': state['kv'].get(cmd['key'])}
        elif op == 'put':
            if identity in state['results']:
                result = state['results'][identity]
            else:
                prev = state['kv'].get(cmd['key'])
                state['kv'][cmd['key']] = cmd['value']
                result = {'old': prev}
                state['results'][identity] = result
        elif op == 'cas':
            if identity in state['results']:
                result = state['results'][identity]
            else:
                prev = state['kv'].get(cmd['key'])
                swapped = (prev == cmd['expected'])
                if swapped:
                    state['kv'][cmd['key']] = cmd['value']
                result = {'old': prev, 'swapped': swapped}
                state['results'][identity] = result
        elif op == 'config_joint':
            pass
        elif op == 'config_final':
            result = {'voters': sorted(cmd['voters'])}
            state['base_voters'] = sorted(cmd['voters'])
            state['results'][identity] = result
            if memory.get('role') == 'leader' and node_id not in state['base_voters']:
                memory['role'] = 'follower'
                memory['leader_id'] = None

        idx_str = str(state['last_applied'])
        cids = memory.get('pending_calls', {}).pop(idx_str, [])
        if result is not None:
            for cid in cids:
                effects.append({'type': 'reply', 'call_id': cid, 'result': result})
            if op == 'config_final':
                reconfig_cid = memory.get('pending_reconfig_calls', {}).pop(identity, None)
                if reconfig_cid:
                    effects.append({'type': 'reply', 'call_id': reconfig_cid, 'result': result})


def check_joint_config_advance(node_id, members, state, memory, effects):
    if memory.get('role') != 'leader':
        return
    # Find latest config entry in log
    latest_joint = None
    has_subsequent_final = False
    for entry in reversed(state['log']):
        op = entry.get('command', {}).get('op')
        if op == 'config_final':
            has_subsequent_final = True
            break
        elif op == 'config_joint':
            latest_joint = entry
            break
    if latest_joint is not None and not has_subsequent_final:
        if latest_joint['index'] <= state['commit_index']:
            # config_joint is committed; append config_final
            new_voters = sorted(latest_joint['command']['new_voters'])
            idx = len(state['log']) + 1
            cmd = {'op': 'config_final', 'request_id': latest_joint['command']['request_id'], 'voters': new_voters}
            state['log'].append({'term': state['term'], 'index': idx, 'command': cmd})
            memory['match_index'][node_id] = idx
            broadcast_append_entries(node_id, members, state, memory, effects)


def check_commit_advance(node_id, members, state, memory, effects):
    if memory.get('role') != 'leader':
        return
    for N in range(len(state['log']), state['commit_index'], -1):
        if state['log'][N - 1]['term'] == state['term']:
            replicated = [node_id] + [m for m in members if memory['match_index'].get(m, 0) >= N]
            config = get_active_config(state)
            if has_quorum(replicated, config):
                state['commit_index'] = N
                break
    if state['commit_index'] > state['last_applied']:
        apply_entries(node_id, state, memory, effects)
        check_joint_config_advance(node_id, members, state, memory, effects)


def handle_client_request(node_id, members, state, memory, effects, call_id, request):
    identity = request['request_id']
    op = request['op']

    # 1. Deduplication for already executed write / reconfigure
    if op != 'get' and identity in state['results']:
        effects.append({'type': 'reply', 'call_id': call_id, 'result': state['results'][identity]})
        return

    # If not leader, forward to leader or retry
    if memory.get('role') != 'leader':
        leader = memory.get('leader_id')
        if leader and leader != node_id:
            effects.append({
                'type': 'send',
                'target': leader,
                'body': {'type': 'forward', 'call_id': call_id, 'request': request}
            })
        else:
            effects.append({'type': 'retry', 'call_id': call_id})
        return

    # Leader processing
    # Check if this request is already pending in the log
    if op != 'get':
        for entry in state['log']:
            if entry.get('command', {}).get('request_id') == identity:
                idx_str = str(entry['index'])
                memory.setdefault('pending_calls', {}).setdefault(idx_str, []).append(call_id)
                if op == 'reconfigure':
                    memory.setdefault('pending_reconfig_calls', {})[identity] = call_id
                return

    if op == 'reconfigure':
        target_voters = sorted(request['voters'])
        active_config = get_active_config(state)
        current_voters = sorted(active_config['voters'])
        memory.setdefault('pending_reconfig_calls', {})[identity] = call_id

        if target_voters == current_voters and active_config.get('joint') is None:
            cmd = {'op': 'config_final', 'request_id': identity, 'voters': target_voters}
        else:
            cmd = {'op': 'config_joint', 'request_id': identity, 'old_voters': current_voters, 'new_voters': target_voters}

        idx = len(state['log']) + 1
        entry = {'term': state['term'], 'index': idx, 'command': cmd}
        state['log'].append(entry)
        memory['match_index'][node_id] = idx
        memory.setdefault('pending_calls', {}).setdefault(str(idx), []).append(call_id)
        broadcast_append_entries(node_id, members, state, memory, effects)
        check_commit_advance(node_id, members, state, memory, effects)
        return

    # Put / Cas / Get
    idx = len(state['log']) + 1
    entry = {'term': state['term'], 'index': idx, 'command': deepcopy(request)}
    state['log'].append(entry)
    memory['match_index'][node_id] = idx
    memory.setdefault('pending_calls', {}).setdefault(str(idx), []).append(call_id)
    broadcast_append_entries(node_id, members, state, memory, effects)
    check_commit_advance(node_id, members, state, memory, effects)


def step(node_id, members, durable, volatile, event):
    if durable:
        state = deepcopy(durable)
    else:
        state = {
            'term': 0,
            'voted_for': None,
            'log': [],
            'commit_index': 0,
            'last_applied': 0,
            'kv': {},
            'results': {},
            'base_voters': sorted(event.get('initial_voters', members)),
        }

    memory = deepcopy(volatile)
    effects = []

    if event['type'] == 'boot':
        if not durable and 'initial_voters' in event:
            state['base_voters'] = sorted(event['initial_voters'])
        memory = {
            'role': 'follower',
            'leader_id': None,
            'election_ticks': event['election_ticks'],
            'heartbeat_ticks': event['heartbeat_ticks'],
            'election_timer': 0,
            'heartbeat_timer': 0,
            'votes_received': [],
            'next_index': {},
            'match_index': {},
            'pending_calls': {},
            'pending_reconfig_calls': {},
        }
        apply_entries(node_id, state, memory, effects)

    elif event['type'] == 'tick':
        if memory.get('role') == 'leader':
            memory['heartbeat_timer'] = memory.get('heartbeat_timer', 0) + 1
            if memory['heartbeat_timer'] >= memory.get('heartbeat_ticks', 2):
                memory['heartbeat_timer'] = 0
                broadcast_append_entries(node_id, members, state, memory, effects)
        else:
            memory['election_timer'] = memory.get('election_timer', 0) + 1
            if memory['election_timer'] >= memory.get('election_ticks', 10):
                memory['election_timer'] = 0
                config = get_active_config(state)
                if is_voter(node_id, config):
                    # Start election
                    state['term'] += 1
                    state['voted_for'] = node_id
                    memory['role'] = 'candidate'
                    memory['votes_received'] = [node_id]
                    memory['leader_id'] = None
                    last_idx, last_term = get_last_log_info(state)

                    if has_quorum(memory['votes_received'], config):
                        # Single voter cluster
                        memory['role'] = 'leader'
                        memory['leader_id'] = node_id
                        memory['heartbeat_timer'] = 0
                        for m in members:
                            memory['next_index'][m] = len(state['log']) + 1
                            memory['match_index'][m] = 0
                        memory['match_index'][node_id] = len(state['log'])
                        # NO-OP
                        idx = len(state['log']) + 1
                        state['log'].append({'term': state['term'], 'index': idx, 'command': {'op': 'noop'}})
                        memory['match_index'][node_id] = idx
                        broadcast_append_entries(node_id, members, state, memory, effects)
                        check_commit_advance(node_id, members, state, memory, effects)
                    else:
                        for m in members:
                            if m != node_id:
                                effects.append({
                                    'type': 'send',
                                    'target': m,
                                    'body': {
                                        'type': 'request_vote',
                                        'term': state['term'],
                                        'candidate_id': node_id,
                                        'last_log_index': last_idx,
                                        'last_log_term': last_term,
                                    }
                                })

    elif event['type'] == 'client':
        handle_client_request(node_id, members, state, memory, effects, event['call_id'], event['request'])

    elif event['type'] == 'message':
        body = event['body']
        msg_type = body.get('type')
        source = event['source']
        msg_term = body.get('term', 0)

        if msg_term > state['term']:
            state['term'] = msg_term
            state['voted_for'] = None
            memory['role'] = 'follower'
            memory['leader_id'] = None

        if msg_type == 'forward':
            handle_client_request(node_id, members, state, memory, effects, body['call_id'], body['request'])

        elif msg_type == 'request_vote':
            cand_term = body['term']
            cand_id = body['candidate_id']
            cand_last_idx = body['last_log_index']
            cand_last_term = body['last_log_term']

            vote_granted = False
            config = get_active_config(state)

            if cand_term == state['term'] and is_voter(cand_id, config):
                if state['voted_for'] is None or state['voted_for'] == cand_id:
                    my_last_idx, my_last_term = get_last_log_info(state)
                    log_ok = (cand_last_term > my_last_term) or (cand_last_term == my_last_term and cand_last_idx >= my_last_idx)
                    if log_ok:
                        vote_granted = True
                        state['voted_for'] = cand_id
                        memory['election_timer'] = 0

            effects.append({
                'type': 'send',
                'target': source,
                'body': {
                    'type': 'request_vote_reply',
                    'term': state['term'],
                    'vote_granted': vote_granted,
                }
            })

        elif msg_type == 'request_vote_reply':
            if memory.get('role') == 'candidate' and body.get('term') == state['term']:
                if body.get('vote_granted'):
                    if source not in memory['votes_received']:
                        memory['votes_received'].append(source)
                    config = get_active_config(state)
                    if has_quorum(memory['votes_received'], config):
                        memory['role'] = 'leader'
                        memory['leader_id'] = node_id
                        memory['heartbeat_timer'] = 0
                        for m in members:
                            memory['next_index'][m] = len(state['log']) + 1
                            memory['match_index'][m] = 0
                        memory['match_index'][node_id] = len(state['log'])
                        # Append NO-OP entry
                        idx = len(state['log']) + 1
                        state['log'].append({'term': state['term'], 'index': idx, 'command': {'op': 'noop'}})
                        memory['match_index'][node_id] = idx
                        broadcast_append_entries(node_id, members, state, memory, effects)
                        check_commit_advance(node_id, members, state, memory, effects)

        elif msg_type == 'append_entries':
            if body['term'] == state['term']:
                if memory.get('role') == 'candidate':
                    memory['role'] = 'follower'
                memory['leader_id'] = body['leader_id']
                memory['election_timer'] = 0

            if body['term'] < state['term']:
                effects.append({
                    'type': 'send',
                    'target': source,
                    'body': {
                        'type': 'append_entries_reply',
                        'term': state['term'],
                        'success': False,
                        'match_index': len(state['log']),
                    }
                })
            else:
                prev_idx = body['prev_log_index']
                prev_term = body['prev_log_term']

                if prev_idx > len(state['log']):
                    effects.append({
                        'type': 'send',
                        'target': source,
                        'body': {
                            'type': 'append_entries_reply',
                            'term': state['term'],
                            'success': False,
                            'match_index': len(state['log']),
                        }
                    })
                elif prev_idx > 0 and state['log'][prev_idx - 1]['term'] != prev_term:
                    effects.append({
                        'type': 'send',
                        'target': source,
                        'body': {
                            'type': 'append_entries_reply',
                            'term': state['term'],
                            'success': False,
                            'match_index': prev_idx - 1,
                        }
                    })
                else:
                    # Log matching succeeded
                    for i, entry in enumerate(body['entries']):
                        idx = prev_idx + 1 + i
                        if idx <= len(state['log']):
                            if state['log'][idx - 1]['term'] != entry['term']:
                                state['log'] = state['log'][:idx - 1]
                                state['log'].append(entry)
                        else:
                            state['log'].append(entry)

                    match_index = prev_idx + len(body['entries'])

                    if body['leader_commit'] > state['commit_index']:
                        state['commit_index'] = min(body['leader_commit'], len(state['log']))
                        apply_entries(node_id, state, memory, effects)

                    effects.append({
                        'type': 'send',
                        'target': source,
                        'body': {
                            'type': 'append_entries_reply',
                            'term': state['term'],
                            'success': True,
                            'match_index': match_index,
                        }
                    })

        elif msg_type == 'append_entries_reply':
            if memory.get('role') == 'leader' and body.get('term') == state['term']:
                if body.get('success'):
                    match_idx = body.get('match_index', 0)
                    memory['match_index'][source] = max(memory['match_index'].get(source, 0), match_idx)
                    memory['next_index'][source] = memory['match_index'][source] + 1
                    check_commit_advance(node_id, members, state, memory, effects)
                else:
                    follower_match = body.get('match_index', 0)
                    memory['next_index'][source] = max(1, min(memory['next_index'].get(source, 1) - 1, follower_match + 1))
                    send_append_entries(node_id, source, state, memory, effects)

    if state != durable:
        effects.insert(0, {'type': 'persist', 'state': state})

    return {'volatile': memory, 'effects': effects}
