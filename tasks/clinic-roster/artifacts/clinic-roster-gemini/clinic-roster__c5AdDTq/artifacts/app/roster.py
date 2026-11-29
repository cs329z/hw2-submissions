#!/usr/bin/env python3
import sys
import json
import time
import random

class PersonSolver:
    def __init__(self, person, days=28):
        self.person = person
        self.days = days
        self.sid = person['id']
        self.is_senior = person['senior']
        self.min_s = person['min_shifts']
        self.max_s = person['max_shifts']
        self.leave = set(person['leave'])
        self.off_req = set(person['off_requests'])
        self.avoid_n = person['avoid_nights']
        
        hist = person['history']
        ws0 = 0
        for c in reversed(hist):
            if c != '-':
                ws0 += 1
            else:
                break
        ns0 = 0
        for c in reversed(hist):
            if c == 'N':
                ns0 += 1
            else:
                break
        pnr0 = 0
        if hist[-1] != 'N':
            if hist[-1] == '-' and len(hist) >= 2 and hist[-2] == 'N':
                pnr0 = 1
        self.init_state = (hist[-1], ws0, ns0, pnr0, 0, 0, 0, False)
        
        self.shifts_allowed = []
        for day in range(days):
            if day in self.leave:
                self.shifts_allowed.append(['-'])
            else:
                self.shifts_allowed.append(['-', 'E', 'L', 'N'])

    def solve(self, rewards):
        days = self.days
        dp_layers = [None] * (days + 1)
        dp_layers[0] = {self.init_state: 0.0}
        backpointers = [None] * days
        
        for day in range(days):
            prev_layer = dp_layers[day]
            curr_layer = {}
            bp = {}
            shifts_allowed = self.shifts_allowed[day]
            is_sat = (day in (5, 12, 19, 26))
            is_sun = (day in (6, 13, 20, 27))
            day_rewards = rewards[day]
            off_today = (day in self.off_req)
            
            for state, cost in prev_layer.items():
                prev_shift, ws, ns, pnr, sc, wknds, sat_w, iso_cand = state
                for s in shifts_allowed:
                    if prev_shift == 'N' and s in ('E', 'L'):
                        continue
                    if prev_shift == 'L' and s == 'E':
                        continue
                    if pnr > 0 and s != '-':
                        continue
                    
                    if s != '-':
                        if ws >= 5:
                            continue
                        next_ws = ws + 1
                        next_sc = sc + 1
                        if next_sc > self.max_s:
                            continue
                    else:
                        next_ws = 0
                        next_sc = sc
                        
                    if s == 'N':
                        if ns >= 3:
                            continue
                        next_ns = ns + 1
                    else:
                        next_ns = 0
                        
                    if prev_shift == 'N' and s != 'N':
                        next_pnr = 1
                    elif pnr > 0:
                        next_pnr = pnr - 1
                    else:
                        next_pnr = 0
                        
                    edge_cost = 0.0
                    if s != '-':
                        if off_today:
                            edge_cost += 10.0
                        if s == 'N' and self.avoid_n:
                            edge_cost += 6.0
                        edge_cost -= day_rewards[s]
                            
                    if iso_cand and s == '-':
                        edge_cost += 4.0
                        
                    next_iso_cand = (day < 27 and s != '-' and prev_shift == '-')
                    
                    next_sat_w = sat_w
                    next_wknds = wknds
                    if is_sat:
                        next_sat_w = 1 if s != '-' else 0
                    elif is_sun:
                        if sat_w == 1 or s != '-':
                            next_wknds = wknds + 1
                        next_sat_w = 0
                        
                    next_state = (s, next_ws, next_ns, next_pnr, next_sc, next_wknds, next_sat_w, next_iso_cand)
                    tot_c = cost + edge_cost
                    if next_state not in curr_layer or tot_c < curr_layer[next_state]:
                        curr_layer[next_state] = tot_c
                        bp[next_state] = (state, s)
                        
            dp_layers[day + 1] = curr_layer
            backpointers[day] = bp
            
        best_state = None
        best_cost = float('inf')
        for state, cost in dp_layers[days].items():
            if state[4] >= self.min_s:
                wknds = state[5]
                fin_c = cost + 15.0 * max(0, wknds - 2)
                if fin_c < best_cost:
                    best_cost = fin_c
                    best_state = state
                    
        chars = []
        curr = best_state
        for day in range(days - 1, -1, -1):
            prev_s, ch = backpointers[day][curr]
            chars.append(ch)
            curr = prev_s
        chars.reverse()
        return "".join(chars)

def evaluate_roster(instance, roster):
    days = instance['days']
    for d in range(days):
        counts = {'E': 0, 'L': 0, 'N': 0}
        sen_counts = {'E': 0, 'L': 0, 'N': 0}
        for s in instance['staff']:
            shift = roster[s['id']][d]
            if shift in counts:
                counts[shift] += 1
                if s['senior']:
                    sen_counts[shift] += 1
        for shift in ('E', 'L', 'N'):
            if counts[shift] < instance['demand'][d][shift]:
                return False, 999999
            if sen_counts[shift] < instance['senior_demand'][d][shift]:
                return False, 999999

    for s in instance['staff']:
        sid = s['id']
        sched = roster[sid]
        hist = s['history']
        full = hist + sched
        
        for l_day in s['leave']:
            if sched[l_day] != '-':
                return False, 999999
            
        for d in range(days):
            prev = full[d + 7 - 1]
            curr = full[d + 7]
            if prev == 'N' and curr in ('E', 'L'):
                return False, 999999
            if prev == 'L' and curr == 'E':
                return False, 999999
            
        cw = 0
        for d in range(35):
            if full[d] != '-':
                cw += 1
                if cw > 5:
                    return False, 999999
            else:
                cw = 0
                
        cn = 0
        for d in range(35):
            if full[d] == 'N':
                cn += 1
                if cn > 3:
                    return False, 999999
            else:
                cn = 0
                
        for d in range(35):
            if full[d] == 'N':
                if d + 1 < 35 and full[d + 1] != 'N':
                    if full[d + 1] != '-':
                        return False, 999999
                    if d + 2 < 35 and full[d + 2] != '-':
                        return False, 999999

        total_shifts = sum(1 for c in sched if c != '-')
        if total_shifts < s['min_shifts'] or total_shifts > s['max_shifts']:
            return False, 999999

    soft_cost = 0
    for s in instance['staff']:
        sid = s['id']
        sched = roster[sid]
        hist = s['history']
        full = hist + sched
        
        for req_day in s['off_requests']:
            if sched[req_day] != '-':
                soft_cost += 10
                
        if s['avoid_nights']:
            for d in range(days):
                if sched[d] == 'N':
                    soft_cost += 6
                    
        weekends_worked = 0
        for sat, sun in [(5, 6), (12, 13), (19, 20), (26, 27)]:
            if sched[sat] != '-' or sched[sun] != '-':
                weekends_worked += 1
        if weekends_worked > 2:
            soft_cost += 15 * (weekends_worked - 2)
            
        for d in range(27):
            if sched[d] != '-':
                prev_off = (full[d + 7 - 1] == '-')
                next_off = (sched[d + 1] == '-')
                if prev_off and next_off:
                    soft_cost += 4

    return True, soft_cost

def solve_roster(instance, time_limit=55.0):
    t0 = time.time()
    days = instance['days']
    staff = instance['staff']
    n_staff = len(staff)
    target_cost = instance['target_cost']
    
    solvers = [PersonSolver(p, days) for p in staff]
    roster = {p['id']: ['-'] * days for p in staff}
    counts = [{s: 0 for s in ('E', 'L', 'N')} for _ in range(days)]
    sen_counts = [{s: 0 for s in ('E', 'L', 'N')} for _ in range(days)]
    
    rw0 = [{s: 0.0 for s in ('E', 'L', 'N')} for _ in range(days)]
    for solver in solvers:
        sched = solver.solve(rw0)
        roster[solver.sid] = list(sched)
        for d in range(days):
            c = sched[d]
            if c != '-':
                counts[d][c] += 1
                if solver.is_senior:
                    sen_counts[d][c] += 1
                
    w = [{s: 2.0 for s in ('E', 'L', 'N')} for _ in range(days)]
    sen_w = [{s: 2.0 for s in ('E', 'L', 'N')} for _ in range(days)]
    
    best_feasible_roster = None
    best_cost = float('inf')
    
    step = 0
    while time.time() - t0 < time_limit:
        step += 1
        elapsed = time.time() - t0
        
        # Adaptive step size if running short on time
        if elapsed < 35.0:
            step_inc = 0.6
        elif elapsed < 45.0:
            step_inc = 1.0
        else:
            step_inc = 2.0

        order = list(range(n_staff))
        random.shuffle(order)
        
        for idx in order:
            solver = solvers[idx]
            sid = solver.sid
            old = roster[sid]
            is_sen = solver.is_senior
            for d in range(days):
                c = old[d]
                if c != '-':
                    counts[d][c] -= 1
                    if is_sen:
                        sen_counts[d][c] -= 1
            rw = []
            for d in range(days):
                rd = {'-': 0.0}
                for s in ('E', 'L', 'N'):
                    r = 0.0
                    dem = instance['demand'][d][s]
                    cur = counts[d][s]
                    if cur < dem:
                        r += w[d][s]
                    if is_sen and sen_counts[d][s] < instance['senior_demand'][d][s]:
                        r += sen_w[d][s]
                    rd[s] = r
                rw.append(rd)
            new = solver.solve(rw)
            roster[sid] = list(new)
            for d in range(days):
                c = new[d]
                if c != '-':
                    counts[d][c] += 1
                    if is_sen:
                        sen_counts[d][c] += 1
                    
        tot_def = 0
        for d in range(days):
            for s in ('E', 'L', 'N'):
                df = max(0, instance['demand'][d][s] - counts[d][s])
                sdf = max(0, instance['senior_demand'][d][s] - sen_counts[d][s])
                tot_def += df + sdf
                if df > 0:
                    w[d][s] += step_inc + 0.1 * df
                else:
                    if counts[d][s] > instance['demand'][d][s]:
                        w[d][s] = max(1.0, w[d][s] - 0.1)
                if sdf > 0:
                    sen_w[d][s] += step_inc + 0.1 * sdf
                else:
                    if sen_counts[d][s] > instance['senior_demand'][d][s]:
                        sen_w[d][s] = max(1.0, sen_w[d][s] - 0.1)
                    
        if tot_def == 0:
            roster_str = {k: "".join(v) for k, v in roster.items()}
            v, sc = evaluate_roster(instance, roster_str)
            if v and sc < best_cost:
                best_cost = sc
                best_feasible_roster = roster_str
                if best_cost <= target_cost:
                    return best_feasible_roster

    return best_feasible_roster

def main():
    if len(sys.argv) < 3:
        sys.exit(1)
    instance_file = sys.argv[1]
    output_file = sys.argv[2]
    
    with open(instance_file, 'r', encoding='utf-8') as f:
        instance = json.load(f)
        
    roster = solve_roster(instance, time_limit=55.0)
    
    if roster is None:
        sys.exit(1)
        
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(roster, f)
        
    sys.exit(0)

if __name__ == '__main__':
    main()
