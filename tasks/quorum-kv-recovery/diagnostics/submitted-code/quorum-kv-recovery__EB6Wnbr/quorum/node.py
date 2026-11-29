"""Distributed replicated key-value service satisfying the service contract."""
from copy import deepcopy


def get_active_config(log, durable_config):
    for entry in reversed(log):
        if entry.get('type') in ('config', 'joint_config'):
            return entry
    return durable_config


def get_config_at_index(log, index, durable_config):
    for i in range(index - 1, -1, -1):
        if log[i].get('type') in ('config', 'joint_config'):
            return log[i]
    return durable_config


def is_voter(node_id, config):
    if not config:
        return False
    if config.get('type') == 'config':
        return node_id in config.get('voters', [])
    elif config.get('type') == 'joint_config':
        return (node_id in config.get('old', [])) or (node_id in config.get('new', []))
    return False


def has_quorum(nodes, config):
    if not config:
        return False
    nodes_set = set(nodes)
    if config.get('type') == 'config':
        voters = set(config.get('voters', []))
        return len(nodes_set & voters) > len(voters) // 2
    elif config.get('type') == 'joint_config':
        old = set(config.get('old', []))
        new = set(config.get('new', []))
        return (len(nodes_set & old) > len(old) // 2) and (len(nodes_set & new) > len(new) // 2)
    return False


def step(node_id, members, durable, volatile, event):
    # Initialize durable state
    if not durable:
        durable_state = {
            'term': 0,
            'voted_for': None,
            'log': [],
            'commit_index': 0,
            'kv': {},
            'results': {},
            'config': {'type': 'config', 'voters': sorted(event.get('initial_voters', members))}
        }
        state_changed = True
    else:
        durable_state = deepcopy(durable)
        state_changed = False

    term = durable_state['term']
    voted_for = durable_state['voted_for']
    log = durable_state['log']
    commit_index = durable_state['commit_index']
    kv = durable_state['kv']
    results = durable_state['results']
    config = durable_state['config']

    # Initialize volatile state
    if not volatile:
        memory = {
            'role': 'follower',
            'leader_id': None,
            'election_ticks': event.get('election_ticks', 10),
            'heartbeat_ticks': event.get('heartbeat_ticks', 2),
            'election_timer': 0,
            'heartbeat_timer': 0,
            'votes_received': [],
            'next_index': {},
            'match_index': {},
            'pending_replies': {}  # req_id -> list of call_ids
        }
    else:
        memory = deepcopy(volatile)

    effects = []

    def persist_if_changed():
        nonlocal state_changed
        if state_changed:
            durable_state['term'] = term
            durable_state['voted_for'] = voted_for
            durable_state['log'] = log
            durable_state['commit_index'] = commit_index
            durable_state['kv'] = kv
            durable_state['results'] = results
            durable_state['config'] = config
            effects.insert(0, {'type': 'persist', 'state': deepcopy(durable_state)})
            state_changed = False

    def send_append_entries(target):
        t_next = memory['next_index'].get(target, len(log) + 1)
        prev_idx = t_next - 1
        prev_term = log[prev_idx - 1]['term'] if prev_idx > 0 else 0
        entries = log[prev_idx:]
        effects.append({
            'type': 'send',
            'target': target,
            'body': {
                'type': 'append_entries',
                'term': term,
                'leader_id': node_id,
                'prev_log_index': prev_idx,
                'prev_log_term': prev_term,
                'entries': entries,
                'leader_commit': commit_index
            }
        })

    def broadcast_append_entries():
        for m in members:
            if m != node_id:
                send_append_entries(m)

    def apply_entries(up_to):
        nonlocal commit_index, config, state_changed
        while commit_index < up_to:
            commit_index += 1
            entry = log[commit_index - 1]
            e_type = entry.get('type')
            req_id = entry.get('request_id')

            if e_type == 'kv':
                op = entry['op']
                key = entry['key']
                prev = kv.get(key)
                if op == 'put':
                    kv[key] = entry['value']
                    res = {'old': prev}
                elif op == 'cas':
                    swapped = (prev == entry['expected'])
                    if swapped:
                        kv[key] = entry['value']
                    res = {'old': prev, 'swapped': swapped}
                results[req_id] = res
                state_changed = True
                if memory['role'] == 'leader' and req_id in memory['pending_replies']:
                    for cid in memory['pending_replies'].pop(req_id):
                        effects.append({'type': 'reply', 'call_id': cid, 'result': res})

            elif e_type == 'get':
                key = entry['key']
                res = {'value': kv.get(key)}
                if memory['role'] == 'leader' and req_id in memory['pending_replies']:
                    for cid in memory['pending_replies'].pop(req_id):
                        effects.append({'type': 'reply', 'call_id': cid, 'result': res})

            elif e_type == 'joint_config':
                config = {'type': 'joint_config', 'old': entry['old'], 'new': entry['new']}
                state_changed = True
                if memory['role'] == 'leader':
                    # Append final config entry if not already appended
                    already = False
                    for idx in range(commit_index, len(log)):
                        if log[idx].get('type') == 'config' and log[idx].get('request_id') == req_id:
                            already = True
                            break
                    if not already:
                        new_entry = {
                            'index': len(log) + 1,
                            'term': term,
                            'type': 'config',
                            'voters': entry['new'],
                            'request_id': req_id
                        }
                        log.append(new_entry)
                        memory['match_index'][node_id] = len(log)
                        state_changed = True
                        broadcast_append_entries()

            elif e_type == 'config':
                config = {'type': 'config', 'voters': entry['voters']}
                res = {'voters': sorted(entry['voters'])}
                results[req_id] = res
                state_changed = True
                if memory['role'] == 'leader' and req_id in memory['pending_replies']:
                    for cid in memory['pending_replies'].pop(req_id):
                        effects.append({'type': 'reply', 'call_id': cid, 'result': res})

            elif e_type == 'noop':
                state_changed = True

    def check_commit():
        nonlocal commit_index, state_changed
        if memory['role'] != 'leader':
            return
        advance_to = commit_index
        for n in range(commit_index + 1, len(log) + 1):
            if log[n - 1]['term'] == term:
                replicas = [m for m in members if memory['match_index'].get(m, 0) >= n]
                cfg = get_config_at_index(log, n, config)
                if has_quorum(replicas, cfg):
                    advance_to = n
        if advance_to > commit_index:
            apply_entries(advance_to)

    def start_election():
        nonlocal term, voted_for, state_changed
        term += 1
        voted_for = node_id
        memory['role'] = 'candidate'
        memory['leader_id'] = None
        memory['election_timer'] = 0
        memory['votes_received'] = [node_id]
        state_changed = True

        active_cfg = get_active_config(log, config)
        if has_quorum(memory['votes_received'], active_cfg):
            become_leader()
            return

        last_idx = len(log)
        last_t = log[last_idx - 1]['term'] if last_idx > 0 else 0
        for m in members:
            if m != node_id:
                effects.append({
                    'type': 'send',
                    'target': m,
                    'body': {
                        'type': 'request_vote',
                        'term': term,
                        'candidate_id': node_id,
                        'last_log_index': last_idx,
                        'last_log_term': last_t
                    }
                })

    def become_leader():
        nonlocal state_changed
        memory['role'] = 'leader'
        memory['leader_id'] = node_id
        memory['heartbeat_timer'] = 0
        memory['next_index'] = {m: len(log) + 1 for m in members}
        memory['match_index'] = {m: 0 for m in members}
        memory['match_index'][node_id] = len(log) + 1

        # Append noop entry in current term
        noop_entry = {
            'index': len(log) + 1,
            'term': term,
            'type': 'noop'
        }
        log.append(noop_entry)
        memory['match_index'][node_id] = len(log)
        state_changed = True
        broadcast_append_entries()
        check_commit()

    # Event handlers
    ev_type = event['type']

    if ev_type == 'boot':
        memory['election_ticks'] = event['election_ticks']
        memory['heartbeat_ticks'] = event['heartbeat_ticks']
        memory['role'] = 'follower'
        memory['leader_id'] = None
        memory['election_timer'] = 0
        memory['heartbeat_timer'] = 0
        # If durable is fresh boot, config is already initialized above

    elif ev_type == 'tick':
        if memory['role'] == 'leader':
            memory['heartbeat_timer'] += 1
            if memory['heartbeat_timer'] >= memory['heartbeat_ticks']:
                memory['heartbeat_timer'] = 0
                broadcast_append_entries()
        else:
            active_cfg = get_active_config(log, config)
            if is_voter(node_id, active_cfg):
                memory['election_timer'] += 1
                if memory['election_timer'] >= memory['election_ticks']:
                    start_election()

    elif ev_type == 'client':
        req = event['request']
        call_id = event['call_id']
        req_id = req['request_id']
        op = req['op']

        if op != 'get' and req_id in results:
            effects.append({'type': 'reply', 'call_id': call_id, 'result': results[req_id]})
        elif memory['role'] == 'leader':
            # Check if this request is already in the log
            existing_idx = None
            for i, entry in enumerate(log):
                if entry.get('request_id') == req_id:
                    existing_idx = i + 1
                    break

            if existing_idx is not None:
                if req_id not in memory['pending_replies']:
                    memory['pending_replies'][req_id] = []
                if call_id not in memory['pending_replies'][req_id]:
                    memory['pending_replies'][req_id].append(call_id)
            else:
                if req_id not in memory['pending_replies']:
                    memory['pending_replies'][req_id] = []
                memory['pending_replies'][req_id].append(call_id)

                if op in ('put', 'cas'):
                    new_entry = {
                        'index': len(log) + 1,
                        'term': term,
                        'type': 'kv',
                        'op': op,
                        'key': req['key'],
                        'value': req.get('value'),
                        'expected': req.get('expected'),
                        'request_id': req_id
                    }
                    log.append(new_entry)
                    memory['match_index'][node_id] = len(log)
                    state_changed = True
                    broadcast_append_entries()
                    check_commit()

                elif op == 'get':
                    new_entry = {
                        'index': len(log) + 1,
                        'term': term,
                        'type': 'get',
                        'key': req['key'],
                        'request_id': req_id
                    }
                    log.append(new_entry)
                    memory['match_index'][node_id] = len(log)
                    state_changed = True
                    broadcast_append_entries()
                    check_commit()

                elif op == 'reconfigure':
                    target = sorted(req['voters'])
                    active_cfg = get_active_config(log, config)
                    curr_voters = active_cfg.get('voters') if active_cfg.get('type') == 'config' else active_cfg.get('new')
                    if target == curr_voters:
                        new_entry = {
                            'index': len(log) + 1,
                            'term': term,
                            'type': 'config',
                            'voters': target,
                            'request_id': req_id
                        }
                    else:
                        new_entry = {
                            'index': len(log) + 1,
                            'term': term,
                            'type': 'joint_config',
                            'old': curr_voters,
                            'new': target,
                            'request_id': req_id
                        }
                    log.append(new_entry)
                    memory['match_index'][node_id] = len(log)
                    state_changed = True
                    broadcast_append_entries()
                    check_commit()
        else:
            # Not leader
            if memory['leader_id'] is not None and memory['leader_id'] != node_id:
                effects.append({
                    'type': 'send',
                    'target': memory['leader_id'],
                    'body': {
                        'type': 'forward_client',
                        'call_id': call_id,
                        'request': req
                    }
                })
            else:
                effects.append({'type': 'retry', 'call_id': call_id})

    elif ev_type == 'message':
        source = event['source']
        body = event['body']
        msg_type = body.get('type')

        if msg_type == 'request_vote':
            req_term = body['term']
            cand_id = body['candidate_id']
            cand_last_idx = body['last_log_index']
            cand_last_term = body['last_log_term']

            if req_term > term:
                term = req_term
                voted_for = None
                memory['role'] = 'follower'
                memory['leader_id'] = None
                state_changed = True

            vote_granted = False
            if req_term == term:
                my_last_idx = len(log)
                my_last_term = log[my_last_idx - 1]['term'] if my_last_idx > 0 else 0
                log_ok = (cand_last_term > my_last_term) or (
                    cand_last_term == my_last_term and cand_last_idx >= my_last_idx
                )
                active_cfg = get_active_config(log, config)
                is_cand_voter = is_voter(cand_id, active_cfg)

                if (voted_for is None or voted_for == cand_id) and log_ok and is_cand_voter:
                    vote_granted = True
                    voted_for = cand_id
                    memory['election_timer'] = 0
                    state_changed = True

            effects.append({
                'type': 'send',
                'target': source,
                'body': {
                    'type': 'request_vote_reply',
                    'term': term,
                    'vote_granted': vote_granted
                }
            })

        elif msg_type == 'request_vote_reply':
            r_term = body['term']
            if r_term > term:
                term = r_term
                voted_for = None
                memory['role'] = 'follower'
                memory['leader_id'] = None
                state_changed = True
            elif memory['role'] == 'candidate' and r_term == term:
                if body['vote_granted']:
                    if source not in memory['votes_received']:
                        memory['votes_received'].append(source)
                    active_cfg = get_active_config(log, config)
                    if has_quorum(memory['votes_received'], active_cfg):
                        become_leader()

        elif msg_type == 'append_entries':
            req_term = body['term']
            if req_term < term:
                effects.append({
                    'type': 'send',
                    'target': source,
                    'body': {
                        'type': 'append_entries_reply',
                        'term': term,
                        'success': False,
                        'match_index': len(log)
                    }
                })
            else:
                if req_term > term:
                    term = req_term
                    voted_for = None
                    state_changed = True

                if memory['role'] != 'follower':
                    memory['role'] = 'follower'

                memory['leader_id'] = body['leader_id']
                memory['election_timer'] = 0

                prev_idx = body['prev_log_index']
                prev_t = body['prev_log_term']

                if prev_idx > len(log):
                    effects.append({
                        'type': 'send',
                        'target': source,
                        'body': {
                            'type': 'append_entries_reply',
                            'term': term,
                            'success': False,
                            'match_index': len(log)
                        }
                    })
                elif prev_idx > 0 and log[prev_idx - 1]['term'] != prev_t:
                    log = log[:prev_idx - 1]
                    state_changed = True
                    effects.append({
                        'type': 'send',
                        'target': source,
                        'body': {
                            'type': 'append_entries_reply',
                            'term': term,
                            'success': False,
                            'match_index': len(log)
                        }
                    })
                else:
                    # Log matches at prev_idx
                    insert_pos = prev_idx
                    for i, entry in enumerate(body['entries']):
                        idx = insert_pos + i + 1
                        if idx <= len(log):
                            if log[idx - 1]['term'] != entry['term']:
                                log = log[:idx - 1]
                                log.append(entry)
                                state_changed = True
                        else:
                            log.append(entry)
                            state_changed = True

                    leader_commit = body['leader_commit']
                    if leader_commit > commit_index:
                        apply_entries(min(leader_commit, len(log)))

                    effects.append({
                        'type': 'send',
                        'target': source,
                        'body': {
                            'type': 'append_entries_reply',
                            'term': term,
                            'success': True,
                            'match_index': len(log)
                        }
                    })

        elif msg_type == 'append_entries_reply':
            r_term = body['term']
            if r_term > term:
                term = r_term
                voted_for = None
                memory['role'] = 'follower'
                memory['leader_id'] = None
                state_changed = True
            elif memory['role'] == 'leader' and r_term == term:
                if body['success']:
                    memory['match_index'][source] = max(memory['match_index'].get(source, 0), body['match_index'])
                    memory['next_index'][source] = memory['match_index'][source] + 1
                    check_commit()
                else:
                    hint = body.get('match_index', 0)
                    curr_next = memory['next_index'].get(source, len(log) + 1)
                    memory['next_index'][source] = max(1, min(curr_next - 1, hint + 1))
                    send_append_entries(source)

        elif msg_type == 'forward_client':
            f_req = body['request']
            f_cid = body['call_id']
            f_req_id = f_req['request_id']
            f_op = f_req['op']

            if f_op != 'get' and f_req_id in results:
                effects.append({'type': 'reply', 'call_id': f_cid, 'result': results[f_req_id]})
            elif memory['role'] == 'leader':
                # Treat as client request on leader
                existing_idx = None
                for i, entry in enumerate(log):
                    if entry.get('request_id') == f_req_id:
                        existing_idx = i + 1
                        break

                if existing_idx is not None:
                    if f_req_id not in memory['pending_replies']:
                        memory['pending_replies'][f_req_id] = []
                    if f_cid not in memory['pending_replies'][f_req_id]:
                        memory['pending_replies'][f_req_id].append(f_cid)
                else:
                    if f_req_id not in memory['pending_replies']:
                        memory['pending_replies'][f_req_id] = []
                    memory['pending_replies'][f_req_id].append(f_cid)

                    if f_op in ('put', 'cas'):
                        new_entry = {
                            'index': len(log) + 1,
                            'term': term,
                            'type': 'kv',
                            'op': f_op,
                            'key': f_req['key'],
                            'value': f_req.get('value'),
                            'expected': f_req.get('expected'),
                            'request_id': f_req_id
                        }
                        log.append(new_entry)
                        memory['match_index'][node_id] = len(log)
                        state_changed = True
                        broadcast_append_entries()
                        check_commit()

                    elif f_op == 'get':
                        new_entry = {
                            'index': len(log) + 1,
                            'term': term,
                            'type': 'get',
                            'key': f_req['key'],
                            'request_id': f_req_id
                        }
                        log.append(new_entry)
                        memory['match_index'][node_id] = len(log)
                        state_changed = True
                        broadcast_append_entries()
                        check_commit()

                    elif f_op == 'reconfigure':
                        target = sorted(f_req['voters'])
                        active_cfg = get_active_config(log, config)
                        curr_voters = active_cfg.get('voters') if active_cfg.get('type') == 'config' else active_cfg.get('new')
                        if target == curr_voters:
                            new_entry = {
                                'index': len(log) + 1,
                                'term': term,
                                'type': 'config',
                                'voters': target,
                                'request_id': f_req_id
                            }
                        else:
                            new_entry = {
                                'index': len(log) + 1,
                                'term': term,
                                'type': 'joint_config',
                                'old': curr_voters,
                                'new': target,
                                'request_id': f_req_id
                            }
                        log.append(new_entry)
                        memory['match_index'][node_id] = len(log)
                        state_changed = True
                        broadcast_append_entries()
                        check_commit()
            else:
                effects.append({'type': 'retry', 'call_id': f_cid})

    persist_if_changed()
    return {'volatile': memory, 'effects': effects}
