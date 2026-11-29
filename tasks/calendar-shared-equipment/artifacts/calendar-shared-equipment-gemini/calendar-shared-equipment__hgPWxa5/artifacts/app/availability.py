import sys
import json

OFFICE_CONFIG = {
    'Hill': {
        'grid': 10,
        'rem': 3,
        'buffers': {
            'busy': (7, 4),
            'travel': (12, 16),
            'tentative': (0, 8),
        }
    },
    'Lake': {
        'grid': 15,
        'rem': 0,
        'buffers': {
            'busy': (10, 10),
            'travel': (5, 20),
            'tentative': (0, 0),
        }
    },
    'Park': {
        'grid': 12,
        'rem': 5,
        'buffers': {
            'busy': (4, 11),
            'travel': (14, 9),
            'tentative': (3, 0),
        }
    },
    'Pier': {
        'grid': 20,
        'rem': 7,
        'buffers': {
            'busy': (8, 6),
            'travel': (11, 19),
            'tentative': (2, 5),
        }
    },
}

def merge_intervals(intervals):
    if not intervals:
        return []
    intervals = sorted(intervals)
    res = [list(intervals[0])]
    for s, e in intervals[1:]:
        if s <= res[-1][1]:
            res[-1][1] = max(res[-1][1], e)
        else:
            res.append([s, e])
    return res

class Scheduler:
    def __init__(self, office, attendees):
        self.office = office
        self.cfg = OFFICE_CONFIG[office]
        self.attendees = attendees
        self.req_atts = [a for a in attendees if a.get('role') == 'required']
        self.att_windows = [merge_intervals(a.get('windows', [])) for a in self.req_atts]
        
        self.confirmed = {}
        self.waiting = []

    def check_grid(self, start):
        return (start % self.cfg['grid']) == self.cfg['rem']

    def check_attendees(self, start, end):
        for a, merged_wins in zip(self.req_atts, self.att_windows):
            off = a.get('offset', 0)
            loc_s = start + off
            loc_e = end + off
            if not any(w[0] <= loc_s and loc_e <= w[1] for w in merged_wins):
                return False
            for ev in a.get('events', []):
                status = ev[2]
                if status == 'free':
                    continue
                pre, post = self.cfg['buffers'][status]
                b_s = ev[0] - pre
                b_e = ev[1] + post
                if max(b_s, loc_s) < min(b_e, loc_e):
                    return False
        return True

    def check_room_kit(self, start, end, room, kit, exclude_id=None):
        pre, post = self.cfg['buffers']['busy']
        for c_id, c in self.confirmed.items():
            if c_id == exclude_id:
                continue
            if c['room'] == room:
                b_s = c['start'] - pre
                b_e = c['end'] + post
                if max(b_s, start) < min(b_e, end):
                    return False
            if kit and c['kit']:
                if max(c['start'], start) < min(c['end'], end):
                    return False
        return True

    def can_confirm(self, start, end, room, kit, exclude_id=None):
        if not self.check_grid(start):
            return False
        if not self.check_attendees(start, end):
            return False
        if not self.check_room_kit(start, end, room, kit, exclude_id):
            return False
        return True

    def promote(self):
        i = 0
        while i < len(self.waiting):
            req = self.waiting[i]
            if not req['conflict'] and self.can_confirm(req['start'], req['end'], req['room'], req['kit']):
                self.waiting.pop(i)
                self.confirmed[req['id']] = {
                    'start': req['start'],
                    'end': req['end'],
                    'room': req['room'],
                    'kit': req['kit']
                }
                i = 0
            else:
                i += 1

    def handle_book(self, op):
        op_id = op['id']
        if op_id in self.confirmed or any(r['id'] == op_id for r in self.waiting):
            return
        start = op['start']
        end = start + op['duration']
        room = op['room']
        kit = op['kit']
        if self.can_confirm(start, end, room, kit):
            self.confirmed[op_id] = {'start': start, 'end': end, 'room': room, 'kit': kit}

    def handle_join(self, op):
        op_id = op['id']
        if op_id in self.confirmed or any(r['id'] == op_id for r in self.waiting):
            return
        start = op['start']
        end = start + op['duration']
        room = op['room']
        kit = op['kit']
        conflict = op['conflict']
        
        if not self.check_grid(start):
            return
            
        if not conflict and self.can_confirm(start, end, room, kit):
            self.confirmed[op_id] = {'start': start, 'end': end, 'room': room, 'kit': kit}
        else:
            self.waiting.append({
                'id': op_id,
                'start': start,
                'end': end,
                'room': room,
                'kit': kit,
                'conflict': conflict
            })

    def handle_cancel(self, op):
        op_id = op['id']
        if op_id in self.confirmed:
            del self.confirmed[op_id]
            self.promote()
        else:
            for i, r in enumerate(self.waiting):
                if r['id'] == op_id:
                    self.waiting.pop(i)
                    self.promote()
                    break

    def handle_conflict(self, op):
        op_id = op['id']
        val = op['value']
        for r in self.waiting:
            if r['id'] == op_id:
                r['conflict'] = val
                self.promote()
                break

    def handle_move(self, op):
        op_id = op['id']
        if op_id not in self.confirmed:
            return
        start = op['start']
        end = start + op['duration']
        room = op['room']
        kit = op['kit']
        
        if self.can_confirm(start, end, room, kit, exclude_id=op_id):
            self.confirmed[op_id] = {'start': start, 'end': end, 'room': room, 'kit': kit}
            self.promote()

    def get_report(self):
        return {
            'confirmed': sorted(self.confirmed.keys()),
            'waiting': [r['id'] for r in self.waiting],
            'slots': {k: [v['start'], v['end']] for k, v in self.confirmed.items()}
        }

def main():
    raw_input = sys.stdin.read()
    if not raw_input.strip():
        return
    ledger = json.loads(raw_input)
    office = ledger['office']
    attendees = ledger.get('attendees', [])
    operations = ledger.get('operations', [])

    scheduler = Scheduler(office, attendees)
    for op in operations:
        act = op['action']
        if act == 'book':
            scheduler.handle_book(op)
        elif act == 'join':
            scheduler.handle_join(op)
        elif act == 'cancel':
            scheduler.handle_cancel(op)
        elif act == 'conflict':
            scheduler.handle_conflict(op)
        elif act == 'move':
            scheduler.handle_move(op)

    report = scheduler.get_report()
    print(json.dumps(report))

if __name__ == '__main__':
    main()
