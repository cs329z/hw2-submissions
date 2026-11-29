"""Distributed replicated key-value and configuration service satisfying the contract."""
import json

def step(node_id, members, durable, volatile, event):
    # Initialize durable state if empty
    # durable format:
    # {
    #   'current_term': int,
    #   'voted_for': str or None,
    #   'log': list of {'term': int, 'cmd': dict}, 1-indexed (log[0] is dummy)
    #   'voters': list of str (persisted active voting configuration)
    #   'results': dict (historical request_id -> business_result)
    #   'kv': dict (persisted kv snapshot or executed kv state up to commit_index)
    #   'last_applied': int (commit/applied index up to which kv and results reflect)
    # }
    d_changed = False
    if not durable:
        d = {
            'current_term': 0,
            'voted_for': None,
            'log': [{'term': 0, 'cmd': None}],  # index 0 dummy
            'voters': [],  # will be set on boot if empty
            'results': {},
            'kv': {},
            'last_applied': 0
        }
        d_changed = True
    else:
        # Shallow/deep copy durable
        d = {
            'current_term': durable.get('current_term', 0),
            'voted_for': durable.get('voted_for'),
            'log': list(durable.get('log', [{'term': 0, 'cmd': None}])),
            'voters': list(durable.get('voters', [])),
            'results': dict(durable.get('results', {})),
            'kv': dict(durable.get('kv', {})),
            'last_applied': durable.get('last_applied', 0)
        }

    # Initialize volatile state if empty
    # volatile format:
    # {
    #   'role': 'follower' | 'candidate' | 'leader',
    #   'leader_id': str or None,
    #   'commit_index': int,
    #   'election_ticks': int,
    #   'heartbeat_ticks': int,
    #   'election_timer': int,
    #   'heartbeat_timer': int,
    #   'votes_received': list of str,
    #   'next_index': dict {peer: int},
    #   'match_index': dict {peer: int},
    #   'joint_config': None or {'old': list, 'new': list, 'state': 'joint'|'cold_to_cnew'},
    #   'pending_calls': dict {request_id: list of call_id},
    #   'pending_reads': list of {'call_id': str, 'request_id': str, 'read_index': int, 'acks': list of str, 'key': str}
    # }
    v = dict(volatile) if volatile else {}
    if 'role' not in v:
        v['role'] = 'follower'
        v['leader_id'] = None
        v['commit_index'] = d['last_applied']
        v['election_ticks'] = 10
        v['heartbeat_ticks'] = 2
        v['election_timer'] = 0
        v['heartbeat_timer'] = 0
        v['votes_received'] = []
        v['next_index'] = {}
        v['match_index'] = {}
        v['joint_config'] = None
        v['pending_calls'] = {}
        v['pending_reads'] = []

    effects = []

    def persist_if_needed():
        nonlocal d_changed
        if d_changed:
            effects.append({'type': 'persist', 'state': d})
            d_changed = False

    def send_msg(target, body):
        if target != node_id:
            effects.append({'type': 'send', 'target': target, 'body': body})

    def reply_call(call_id, result):
        effects.append({'type': 'reply', 'call_id': call_id, 'result': result})

    def retry_call(call_id):
        effects.append({'type': 'retry', 'call_id': call_id})

    # Helper: get active config from log or persisted voters
    def get_latest_config():
        # Scan log backwards for reconfigure entries
        for idx in range(len(d['log']) - 1, 0, -1):
            cmd = d['log'][idx]['cmd']
            if cmd and cmd.get('op') == 'reconfigure':
                return cmd['type'], cmd['config']
        return 'single', list(d['voters'])

    def is_quorum(nodes, config_type, config):
        if config_type == 'single':
            voters = config
            count = sum(1 for n in voters if n in nodes)
            return count > len(voters) // 2
        elif config_type == 'joint':
            old_voters = config['old']
            new_voters = config['new']
            c_old = sum(1 for n in old_voters if n in nodes)
            c_new = sum(1 for n in new_voters if n in nodes)
            return (c_old > len(old_voters) // 2) and (c_new > len(new_voters) // 2)
        return False

    def get_all_voters():
        ctype, cfg = get_latest_config()
        if ctype == 'single':
            return set(cfg)
        else:
            return set(cfg['old']) | set(cfg['new'])

    def become_follower(term, leader=None):
        nonlocal d_changed
        if term > d['current_term']:
            d['current_term'] = term
            d['voted_for'] = None
            d_changed = True
        v['role'] = 'follower'
        v['leader_id'] = leader
        v['election_timer'] = 0
        v['votes_received'] = []
        # Clear pending reads / reject
        for pr in v.get('pending_reads', []):
            retry_call(pr['call_id'])
        v['pending_reads'] = []

    def apply_entries():
        nonlocal d_changed
        while v['commit_index'] > d['last_applied']:
            d['last_applied'] += 1
            d_changed = True
            idx = d['last_applied']
            entry = d['log'][idx]
            cmd = entry['cmd']
            if cmd is None:
                # no-op entry
                pass
            elif cmd.get('op') == 'reconfigure':
                c_type = cmd['type']
                c_cfg = cmd['config']
                if c_type == 'single':
                    d['voters'] = sorted(c_cfg)
                    req_id = cmd.get('request_id')
                    if req_id and req_id not in d['results']:
                        d['results'][req_id] = {'voters': d['voters']}
                elif c_type == 'joint':
                    # Joint consensus entry committed
                    pass
                d_changed = True
                if c_type == 'single':
                    req_id = cmd.get('request_id')
                    if req_id and req_id in v['pending_calls']:
                        res = d['results'].get(req_id, {'voters': sorted(c_cfg)})
                        for cid in v['pending_calls'][req_id]:
                            reply_call(cid, res)
                        del v['pending_calls'][req_id]
            else:
                req_id = cmd.get('request_id')
                op = cmd['op']
                res = None
                if req_id in d['results']:
                    res = d['results'][req_id]
                else:
                    key = cmd.get('key')
                    prev = d['kv'].get(key)
                    if op == 'put':
                        d['kv'][key] = cmd['value']
                        res = {'old': prev}
                    elif op == 'cas':
                        swapped = (prev == cmd.get('expected'))
                        if swapped:
                            d['kv'][key] = cmd['value']
                        res = {'old': prev, 'swapped': swapped}
                    if res is not None:
                        d['results'][req_id] = res
                    d_changed = True
                if req_id and req_id in v['pending_calls']:
                    for cid in v['pending_calls'][req_id]:
                        reply_call(cid, res)
                    del v['pending_calls'][req_id]

        # Check pending reads
        if v['pending_reads']:
            remaining_reads = []
            for pr in v['pending_reads']:
                if pr.get('confirmed') and d['last_applied'] >= pr['read_index']:
                    val = d['kv'].get(pr['key'])
                    reply_call(pr['call_id'], {'value': val})
                else:
                    remaining_reads.append(pr)
            v['pending_reads'] = remaining_reads

    def check_and_advance_commit():
        if v['role'] != 'leader':
            return
        last_log_idx = len(d['log']) - 1
        for N in range(last_log_idx, v['commit_index'], -1):
            if d['log'][N]['term'] == d['current_term']:
                # Check quorum match
                matched = [node_id]
                for p, m in v['match_index'].items():
                    if m >= N:
                        matched.append(p)
                ctype, cfg = get_latest_config()
                if is_quorum(matched, ctype, cfg):
                    if N > v['commit_index']:
                        v['commit_index'] = N
                    apply_entries()
                    # If committed entry was joint config and we are leader, append C_new entry
                    committed_entry = d['log'][N]
                    c_cmd = committed_entry.get('cmd')
                    if c_cmd and c_cmd.get('op') == 'reconfigure' and c_cmd.get('type') == 'joint':
                        # Append C_new entry
                        new_cfg = c_cmd['config']['new']
                        req_id = c_cmd.get('request_id')
                        new_entry = {
                            'term': d['current_term'],
                            'cmd': {
                                'op': 'reconfigure',
                                'type': 'single',
                                'config': new_cfg,
                                'request_id': req_id
                            }
                        }
                        d['log'].append(new_entry)
                        d_changed = True
                        send_append_entries_all()
                    break

    def send_append_entries(target):
        prev_idx = v['next_index'].get(target, len(d['log'])) - 1
        if prev_idx < 0:
            prev_idx = 0
        if prev_idx >= len(d['log']):
            prev_idx = len(d['log']) - 1
        prev_term = d['log'][prev_idx]['term']
        entries = d['log'][prev_idx + 1:]
        msg = {
            'type': 'AppendEntries',
            'term': d['current_term'],
            'leader_id': node_id,
            'prev_log_index': prev_idx,
            'prev_log_term': prev_term,
            'entries': entries,
            'leader_commit': v['commit_index']
        }
        send_msg(target, msg)

    def send_append_entries_all():
        for m in members:
            if m != node_id:
                send_append_entries(m)

    def start_election():
        nonlocal d_changed
        v['role'] = 'candidate'
        d['current_term'] += 1
        d['voted_for'] = node_id
        d_changed = True
        v['election_timer'] = 0
        v['votes_received'] = [node_id]
        last_log_idx = len(d['log']) - 1
        last_log_term = d['log'][last_log_idx]['term']

        persist_if_needed()

        ctype, cfg = get_latest_config()
        if is_quorum(v['votes_received'], ctype, cfg):
            become_leader()
            return

        for m in members:
            if m != node_id:
                send_msg(m, {
                    'type': 'RequestVote',
                    'term': d['current_term'],
                    'candidate_id': node_id,
                    'last_log_index': last_log_idx,
                    'last_log_term': last_log_term
                })

    def become_leader():
        nonlocal d_changed
        v['role'] = 'leader'
        v['leader_id'] = node_id
        v['heartbeat_timer'] = 0
        v['next_index'] = {m: len(d['log']) for m in members if m != node_id}
        v['match_index'] = {m: 0 for m in members if m != node_id}
        v['pending_reads'] = []

        # Raft paper §8: append a blank no-op entry to commit entries from prior terms
        no_op_entry = {'term': d['current_term'], 'cmd': None}
        d['log'].append(no_op_entry)
        d_changed = True
        persist_if_needed()
        send_append_entries_all()

    # Event handling
    ev_type = event['type']
    if ev_type == 'boot':
        v['election_ticks'] = event['election_ticks']
        v['heartbeat_ticks'] = event['heartbeat_ticks']
        v['election_timer'] = 0
        v['heartbeat_timer'] = 0
        if not d['voters']:
            d['voters'] = sorted(event.get('initial_voters', members))
            d_changed = True
        persist_if_needed()

    elif ev_type == 'tick':
        if v['role'] == 'leader':
            v['heartbeat_timer'] += 1
            if v['heartbeat_timer'] >= v['heartbeat_ticks']:
                v['heartbeat_timer'] = 0
                send_append_entries_all()
        else:
            v['election_timer'] += 1
            if v['election_timer'] >= v['election_ticks']:
                # Only campaign if we are in the active voter set (or joint config)
                all_voters = get_all_voters()
                if node_id in all_voters:
                    start_election()
                else:
                    v['election_timer'] = 0

    elif ev_type == 'client':
        req = event['request']
        call_id = event['call_id']
        req_id = req['request_id']
        op = req['op']

        # Historical deduplication check first!
        if req_id in d['results']:
            reply_call(call_id, d['results'][req_id])
            persist_if_needed()
            return {'volatile': v, 'effects': effects}

        if v['role'] != 'leader':
            # Not leader -> retry
            retry_call(call_id)
            persist_if_needed()
            return {'volatile': v, 'effects': effects}

        # Check if already pending
        if req_id in v['pending_calls']:
            v['pending_calls'][req_id].append(call_id)
            persist_if_needed()
            return {'volatile': v, 'effects': effects}

        if op == 'get':
            # Read index handling:
            # We must confirm leadership before replying
            # Record read_index = len(d['log']) - 1 (or max commit_index)
            read_idx = max(v['commit_index'], len(d['log']) - 1)
            pr = {
                'call_id': call_id,
                'request_id': req_id,
                'read_index': read_idx,
                'acks': [node_id],
                'key': req['key']
            }
            ctype, cfg = get_latest_config()
            if is_quorum(pr['acks'], ctype, cfg):
                if d['last_applied'] >= read_idx:
                    reply_call(call_id, {'value': d['kv'].get(req['key'])})
                else:
                    v['pending_reads'].append(pr)
            else:
                v['pending_reads'].append(pr)
                # Send heartbeats to confirm leadership
                send_append_entries_all()

        elif op == 'reconfigure':
            # Voters target
            target_voters = sorted(req['voters'])
            ctype, cfg = get_latest_config()
            # If target is already active single config
            if ctype == 'single' and cfg == target_voters:
                # If already applied
                res = {'voters': target_voters}
                d['results'][req_id] = res
                d_changed = True
                reply_call(call_id, res)
            else:
                # Check if there is already an uncommitted reconfigure entry
                has_uncommitted_reconf = False
                for idx in range(v['commit_index'] + 1, len(d['log'])):
                    if d['log'][idx]['cmd'] and d['log'][idx]['cmd'].get('op') == 'reconfigure':
                        has_uncommitted_reconf = True
                        break
                if has_uncommitted_reconf:
                    # Contract: "There is at most one new logical change outstanding"
                    # But if client invokes, retry
                    retry_call(call_id)
                else:
                    current_single = cfg if ctype == 'single' else cfg['new']
                    joint_cmd = {
                        'op': 'reconfigure',
                        'type': 'joint',
                        'config': {'old': current_single, 'new': target_voters},
                        'request_id': req_id
                    }
                    entry = {'term': d['current_term'], 'cmd': joint_cmd}
                    d['log'].append(entry)
                    d_changed = True
                    v['pending_calls'].setdefault(req_id, []).append(call_id)
                    persist_if_needed()
                    send_append_entries_all()
                    check_and_advance_commit()

        else:
            # put / cas
            entry = {'term': d['current_term'], 'cmd': req}
            d['log'].append(entry)
            d_changed = True
            v['pending_calls'].setdefault(req_id, []).append(call_id)
            persist_if_needed()
            send_append_entries_all()
            check_and_advance_commit()

    elif ev_type == 'message':
        body = event['body']
        source = event['source']
        msg_type = body.get('type')

        msg_term = body.get('term', 0)
        if msg_term > d['current_term']:
            become_follower(msg_term)

        if msg_type == 'RequestVote':
            # Raft voting rules
            last_log_idx = len(d['log']) - 1
            last_log_term = d['log'][last_log_idx]['term']
            cand_last_idx = body['last_log_index']
            cand_last_term = body['last_log_term']

            # Check log up-to-date
            up_to_date = (cand_last_term > last_log_term) or (
                cand_last_term == last_log_term and cand_last_idx >= last_log_idx
            )

            vote_granted = False
            if msg_term >= d['current_term'] and (d['voted_for'] is None or d['voted_for'] == body['candidate_id']) and up_to_date:
                vote_granted = True
                d['voted_for'] = body['candidate_id']
                d_changed = True
                v['election_timer'] = 0

            persist_if_needed()
            send_msg(source, {
                'type': 'RequestVoteReply',
                'term': d['current_term'],
                'vote_granted': vote_granted
            })

        elif msg_type == 'RequestVoteReply':
            if v['role'] == 'candidate' and body['term'] == d['current_term']:
                if body['vote_granted']:
                    if source not in v['votes_received']:
                        v['votes_received'].append(source)
                    ctype, cfg = get_latest_config()
                    if is_quorum(v['votes_received'], ctype, cfg):
                        become_leader()

        elif msg_type == 'AppendEntries':
            leader_term = body['term']
            success = False
            match_idx = 0

            if leader_term < d['current_term']:
                success = False
            else:
                # Reset election timer
                v['election_timer'] = 0
                v['leader_id'] = body['leader_id']
                if v['role'] != 'follower':
                    v['role'] = 'follower'

                prev_idx = body['prev_log_index']
                prev_term = body['prev_log_term']

                if prev_idx < len(d['log']) and d['log'][prev_idx]['term'] == prev_term:
                    success = True
                    # Truncate and append entries
                    entries = body['entries']
                    insert_idx = prev_idx + 1
                    for e in entries:
                        if insert_idx < len(d['log']):
                            if d['log'][insert_idx]['term'] != e['term']:
                                d['log'] = d['log'][:insert_idx]
                                d['log'].append(e)
                                d_changed = True
                        else:
                            d['log'].append(e)
                            d_changed = True
                        insert_idx += 1
                    match_idx = prev_idx + len(entries)

                    leader_commit = body['leader_commit']
                    if leader_commit > v['commit_index']:
                        v['commit_index'] = min(leader_commit, len(d['log']) - 1)
                        apply_entries()

            persist_if_needed()
            send_msg(source, {
                'type': 'AppendEntriesReply',
                'term': d['current_term'],
                'success': success,
                'match_index': match_idx,
                'ack_read_term': leader_term if success else None
            })

        elif msg_type == 'AppendEntriesReply':
            if body['term'] == d['current_term'] and v['role'] == 'leader':
                if body['success']:
                    m_idx = body['match_index']
                    if m_idx > v['match_index'].get(source, 0):
                        v['match_index'][source] = m_idx
                        v['next_index'][source] = m_idx + 1
                        check_and_advance_commit()

                    # Check pending reads ack
                    if v['pending_reads']:
                        remaining_reads = []
                        for pr in v['pending_reads']:
                            if source not in pr['acks']:
                                pr['acks'].append(source)
                            ctype, cfg = get_latest_config()
                            if is_quorum(pr['acks'], ctype, cfg):
                                pr['confirmed'] = True
                            if pr.get('confirmed') and d['last_applied'] >= pr['read_index']:
                                reply_call(pr['call_id'], {'value': d['kv'].get(pr['key'])})
                            else:
                                remaining_reads.append(pr)
                        v['pending_reads'] = remaining_reads
                else:
                    # Decrement next_index
                    nxt = v['next_index'].get(source, len(d['log']))
                    if nxt > 1:
                        v['next_index'][source] = nxt - 1
                    send_append_entries(source)

    persist_if_needed()
    return {'volatile': v, 'effects': effects}
