#!/usr/bin/env python3
import sys
import json

OFFICE_CONFIG = {
    'Lake': {
        'grid': 15, 'anchor': 0,
        'busy': (10, 10), 'travel': (5, 20), 'tentative': (0, 0)
    },
    'Hill': {
        'grid': 10, 'anchor': 3,
        'busy': (7, 4), 'travel': (12, 16), 'tentative': (0, 8)
    },
    'Park': {
        'grid': 12, 'anchor': 5,
        'busy': (4, 11), 'travel': (14, 9), 'tentative': (3, 0)
    },
    'Pier': {
        'grid': 20, 'anchor': 7,
        'busy': (8, 6), 'travel': (11, 19), 'tentative': (2, 5)
    }
}

def can_attend(start, end, attendee, office):
    if attendee.get('role') != 'required':
        return True
    offset = attendee.get('offset', 0)
    att_start = start + offset
    att_end = end + offset
    windows = attendee.get('windows', [])
    merged = []
    for ws, we in sorted(windows):
        if merged and ws <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], we))
        else:
            merged.append((ws, we))
    if not any(ws <= att_start and att_end <= we for ws, we in merged):
        return False
    for ev in attendee.get('events', []):
        ev_s, ev_e, status = ev[0], ev[1], ev[2]
        if status == 'free':
            continue
        pre, post = OFFICE_CONFIG[office][status]
        if not (att_end <= ev_s - pre or att_start >= ev_e + post):
            return False
    return True

def can_book(start, duration, room, kit, office, attendees, confirmed, exclude_id=None):
    end = start + duration
    cfg = OFFICE_CONFIG[office]
    if (start % cfg['grid']) != cfg['anchor']:
        return False
    for a in attendees:
        if not can_attend(start, end, a, office):
            return False
    busy_pre, busy_post = cfg['busy']
    for cid, c in confirmed.items():
        if cid == exclude_id:
            continue
        if c['room'] == room:
            if not (end <= c['start'] - busy_pre or start >= c['end'] + busy_post):
                return False
        if kit and c['kit']:
            if not (end <= c['start'] or start >= c['end']):
                return False
    return True

def try_promote(office, attendees, confirmed, waiting):
    promoted = True
    while promoted:
        promoted = False
        for i, item in enumerate(waiting):
            if not item['conflict']:
                if can_book(item['start'], item['duration'], item['room'], item['kit'], office, attendees, confirmed):
                    confirmed[item['id']] = {
                        'id': item['id'],
                        'start': item['start'],
                        'end': item['start'] + item['duration'],
                        'duration': item['duration'],
                        'room': item['room'],
                        'kit': item['kit'],
                    }
                    waiting.pop(i)
                    promoted = True
                    break

def process_ledger(ledger):
    office = ledger['office']
    attendees = ledger.get('attendees', [])
    operations = ledger.get('operations', [])

    confirmed = {}
    waiting = []
    cfg = OFFICE_CONFIG[office]

    for op in operations:
        act = op['action']
        op_id = op['id']
        if act == 'book':
            if op_id in confirmed or any(w['id'] == op_id for w in waiting):
                continue
            if can_book(op['start'], op['duration'], op['room'], op['kit'], office, attendees, confirmed):
                confirmed[op_id] = {
                    'id': op_id,
                    'start': op['start'],
                    'end': op['start'] + op['duration'],
                    'duration': op['duration'],
                    'room': op['room'],
                    'kit': op['kit'],
                }
        elif act == 'join':
            if op_id in confirmed or any(w['id'] == op_id for w in waiting):
                continue
            if (op['start'] % cfg['grid']) != cfg['anchor']:
                continue
            if not op['conflict'] and can_book(op['start'], op['duration'], op['room'], op['kit'], office, attendees, confirmed):
                confirmed[op_id] = {
                    'id': op_id,
                    'start': op['start'],
                    'end': op['start'] + op['duration'],
                    'duration': op['duration'],
                    'room': op['room'],
                    'kit': op['kit'],
                }
            else:
                waiting.append({
                    'id': op_id,
                    'start': op['start'],
                    'duration': op['duration'],
                    'room': op['room'],
                    'kit': op['kit'],
                    'conflict': op['conflict'],
                })
        elif act == 'move':
            if op_id not in confirmed:
                continue
            if can_book(op['start'], op['duration'], op['room'], op['kit'], office, attendees, confirmed, exclude_id=op_id):
                confirmed[op_id] = {
                    'id': op_id,
                    'start': op['start'],
                    'end': op['start'] + op['duration'],
                    'duration': op['duration'],
                    'room': op['room'],
                    'kit': op['kit'],
                }
                try_promote(office, attendees, confirmed, waiting)
        elif act == 'cancel':
            if op_id in confirmed:
                del confirmed[op_id]
                try_promote(office, attendees, confirmed, waiting)
            else:
                for i, w in enumerate(waiting):
                    if w['id'] == op_id:
                        waiting.pop(i)
                        break
        elif act == 'conflict':
            for w in waiting:
                if w['id'] == op_id:
                    w['conflict'] = op['value']
                    try_promote(office, attendees, confirmed, waiting)
                    break

    return {
        'confirmed': sorted(confirmed.keys()),
        'waiting': [w['id'] for w in waiting],
        'slots': {cid: [c['start'], c['end']] for cid, c in confirmed.items()},
    }

def main():
    raw_input = sys.stdin.read()
    if not raw_input.strip():
        return
    ledger = json.loads(raw_input)
    report = process_ledger(ledger)
    print(json.dumps(report))

if __name__ == '__main__':
    main()
