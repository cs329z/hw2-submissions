import json, time, random, sys

def get_initial_state(hist):
    cw = 0
    for c in reversed(hist):
        if c != '-': cw += 1
        else: break
    last_s = hist[-1]
    cn = 0
    for c in reversed(hist):
        if c == 'N': cn += 1
        else: break
    post_n = 0
    if cn == 0 and hist.endswith('N-'): post_n = 1
    return cw, last_s, cn, post_n

def next_state(state, s):
    w, last_s, n, post = state
    if post > 0 and s != '-': return None
    if last_s == 'L' and s == 'E': return None
    if last_s == 'N' and s in ('E', 'L'): return None
    if s == '-':
        new_w = 0; new_last_s = '-'; new_n = 0
        new_post = 1 if last_s == 'N' else (0 if post == 1 else 0)
        return (new_w, new_last_s, new_n, new_post)
    else:
        new_w = w + 1
        if new_w > 5: return None
        new_last_s = s
        new_n = n + 1 if s == 'N' else 0
        if new_n > 3: return None
        return (new_w, new_last_s, new_n, 0)

def optimize_nurse_dp(p, shift_rewards):
    leave = p['leave']
    off_requests = p['off_requests']
    avoid_nights = p['avoid_nights']
    init_dfa = p['init_dfa']
    min_s = p['min_shifts']
    max_s = p['max_shifts']

    dp = {(init_dfa, 0, 0): (0.0, 0, '')}
    
    for d in range(28):
        new_dp = {}
        is_sat = (d in (5, 12, 19, 26))
        is_sun = (d in (6, 13, 20, 27))
        shifts = ['-'] if d in leave else ['-', 'E', 'L', 'N']
        
        for st, (score, soft, path) in dp.items():
            if is_sun: dfa, sc, wknds, sat_w = st
            else: dfa, sc, wknds = st; sat_w = False
                
            for s in shifts:
                nst = next_state(dfa, s)
                if nst is None: continue
                cur_w = (s != '-')
                nsc = sc + (1 if cur_w else 0)
                if nsc > max_s or nsc + (27 - d) < min_s: continue
                
                c_delta = 0
                if cur_w and d in off_requests: c_delta += 10
                if s == 'N' and avoid_nights: c_delta += 6
                if d >= 1 and dfa[0] == 1 and s == '-': c_delta += 4
                
                nwknds = wknds
                if is_sun and (sat_w or cur_w):
                    nwknds += 1
                    if nwknds > 2: c_delta += 15
                
                r_delta = shift_rewards.get((d, s), 0.0)
                new_score = score + r_delta - c_delta
                new_soft = soft + c_delta
                
                nxt_key = (nst, nsc, nwknds, cur_w) if is_sat else (nst, nsc, nwknds)
                if nxt_key not in new_dp or new_dp[nxt_key][0] < new_score:
                    new_dp[nxt_key] = (new_score, new_soft, path + s)
        dp = new_dp
    
    best = None
    for st, (score, soft, path) in dp.items():
        if min_s <= st[1] <= max_s:
            if best is None or score > best[0]: best = (score, soft, path)
    return best

def eval_nurse(p, sched):
    full = p['history'] + ''.join(sched)
    work_cnt = sum(1 for c in sched if c != '-')
    if work_cnt < p['min_shifts'] or work_cnt > p['max_shifts']:
        return False, 999999
    for ld in p['leave']:
        if sched[ld] != '-': return False, 999999
    consec_w = 0; consec_n = 0
    for i in range(35):
        c = full[i]
        if c != '-':
            consec_w += 1
            if consec_w > 5: return False, 999999
        else: consec_w = 0
        if c == 'N':
            consec_n += 1
            if consec_n > 3: return False, 999999
        else: consec_n = 0
        if i < 34:
            c_next = full[i + 1]
            if c == 'L' and c_next == 'E': return False, 999999
            if c == 'N' and c_next in ('E', 'L'): return False, 999999
        if c == 'N' and (i == 34 or full[i + 1] != 'N'):
            if i + 1 < 35 and full[i + 1] != '-': return False, 999999
            if i + 2 < 35 and full[i + 2] != '-': return False, 999999

    soft = 0
    for od in p['off_requests']:
        if sched[od] != '-': soft += 10
    if p['avoid_nights']:
        for c in sched:
            if c == 'N': soft += 6
    wknds = 0
    for sa, su in ((5,6), (12,13), (19,20), (26,27)):
        if sched[sa] != '-' or sched[su] != '-': wknds += 1
    if wknds > 2: soft += 15 * (wknds - 2)
    for i in range(7, 34):
        if full[i] != '-' and full[i - 1] == '-' and full[i + 1] == '-': soft += 4
    return True, soft

def find_feasible_roster(instance):
    days = instance['days']
    staff = instance['staff']
    N = len(staff)
    demands = instance['demand']
    s_demands = instance['senior_demand']
    
    staff_info = []
    for i, p in enumerate(staff):
        cw, last_s, cn, post_n = get_initial_state(p['history'])
        staff_info.append({
            'idx': i, 'id': p['id'], 'senior': p['senior'],
            'min_shifts': p['min_shifts'], 'max_shifts': p['max_shifts'],
            'leave': set(p['leave']), 'off_requests': set(p['off_requests']),
            'avoid_nights': p['avoid_nights'], 'init_dfa': (cw, last_s, cn, post_n),
            'history': p['history']
        })

    for attempt in range(15):
        roster = ['-' * 28 for _ in range(N)]
        total_counts = [{'E': 0, 'L': 0, 'N': 0} for _ in range(28)]
        sen_counts = [{'E': 0, 'L': 0, 'N': 0} for _ in range(28)]
        
        sen_w = 400.0 + (attempt % 5) * 100.0
        tot_w = 400.0
        
        seniors = [p for p in staff_info if p['senior']]
        non_seniors = [p for p in staff_info if not p['senior']]
        random.shuffle(seniors)
        random.shuffle(non_seniors)
        
        for p in seniors:
            rewards = {}
            for d in range(28):
                for s in ['E', 'L', 'N']:
                    scnt = sen_counts[d][s]
                    sdem = s_demands[d][s]
                    cnt = total_counts[d][s]
                    dem = demands[d][s]
                    r = 0.0
                    if scnt < sdem: r += sen_w * (sdem - scnt)
                    elif cnt < dem: r += tot_w * (dem - cnt)
                    else: r -= 30.0
                    rewards[(d, s)] = r
            res = optimize_nurse_dp(p, rewards)
            roster[p['idx']] = res[2]
            for d, s in enumerate(res[2]):
                if s != '-':
                    sen_counts[d][s] += 1
                    total_counts[d][s] += 1
                    
        for p in non_seniors:
            rewards = {}
            for d in range(28):
                for s in ['E', 'L', 'N']:
                    cnt = total_counts[d][s]
                    dem = demands[d][s]
                    r = 0.0
                    if cnt < dem: r += tot_w * (dem - cnt)
                    else: r -= 30.0
                    rewards[(d, s)] = r
            res = optimize_nurse_dp(p, rewards)
            roster[p['idx']] = res[2]
            for d, s in enumerate(res[2]):
                if s != '-':
                    total_counts[d][s] += 1

        def get_defs():
            td = sum(max(0, demands[d][s] - total_counts[d][s]) for d in range(28) for s in ['E','L','N'])
            sd = sum(max(0, s_demands[d][s] - sen_counts[d][s]) for d in range(28) for s in ['E','L','N'])
            return td, sd

        td, sd = get_defs()
        if td == 0 and sd == 0:
            return True, roster, staff_info
            
        for rnd in range(25):
            order = list(range(N))
            random.shuffle(order)
            for idx in order:
                p = staff_info[idx]
                for d, s in enumerate(roster[idx]):
                    if s != '-':
                        total_counts[d][s] -= 1
                        if p['senior']: sen_counts[d][s] -= 1
                rewards = {}
                for d in range(28):
                    for s in ['E', 'L', 'N']:
                        dem = demands[d][s]
                        sdem = s_demands[d][s]
                        cnt = total_counts[d][s]
                        scnt = sen_counts[d][s]
                        r = 0.0
                        if cnt < dem:
                            r += 500.0 * (dem - cnt)
                        else:
                            r -= 50.0 * (cnt - dem + 1)
                        if p['senior']:
                            if scnt < sdem:
                                r += 800.0 * (sdem - scnt)
                        rewards[(d, s)] = r
                res = optimize_nurse_dp(p, rewards)
                roster[idx] = res[2]
                for d, s in enumerate(res[2]):
                    if s != '-':
                        total_counts[d][s] += 1
                        if p['senior']: sen_counts[d][s] += 1
            td, sd = get_defs()
            if td == 0 and sd == 0:
                return True, roster, staff_info

    return False, roster, staff_info

def solve_instance(instance, time_limit=50.0):
    t_start = time.time()
    ok, roster_strings, staff_info = find_feasible_roster(instance)
    assert ok, "Failed to find initial feasible roster"
    
    N = len(staff_info)
    target_cost = instance['target_cost']
    demands = instance['demand']
    s_demands = instance['senior_demand']
    
    roster_arr = [list(s) for s in roster_strings]
    sen_counts = [{'E': 0, 'L': 0, 'N': 0} for _ in range(28)]
    for i, p in enumerate(staff_info):
        for d, s in enumerate(roster_arr[i]):
            if s != '-' and p['senior']: sen_counts[d][s] += 1

    nurse_soft = [0]*N
    for i in range(N):
        _, sft = eval_nurse(staff_info[i], roster_arr[i])
        nurse_soft[i] = sft

    current_soft = sum(nurse_soft)
    best_soft = current_soft
    best_roster = [list(r) for r in roster_arr]
    
    if current_soft <= target_cost:
        return {p['id']: ''.join(roster_arr[p['idx']]) for p in staff_info}

    t_sa_start = time.time()
    remaining = time_limit - (t_sa_start - t_start)
    T_start = 5.0

    while time.time() - t_sa_start < remaining:
        elapsed = time.time() - t_sa_start
        T = max(0.05, T_start * (1.0 - elapsed / remaining))

        p1 = random.randrange(N)
        p2 = random.randrange(N)
        if p1 == p2: continue

        d1 = random.randrange(28)
        d2 = random.randrange(28)
        if d1 == d2: continue

        s1_d1 = roster_arr[p1][d1]; s2_d1 = roster_arr[p2][d1]
        s1_d2 = roster_arr[p1][d2]; s2_d2 = roster_arr[p2][d2]
        if s1_d1 == s2_d1 and s1_d2 == s2_d2: continue

        is_p1_sen = staff_info[p1]['senior']
        is_p2_sen = staff_info[p2]['senior']

        valid = True
        if is_p1_sen != is_p2_sen:
            for day, sa, sb in [(d1, s1_d1, s2_d1), (d2, s1_d2, s2_d2)]:
                if sa != sb:
                    if is_p1_sen:
                        if sa != '-' and sen_counts[day][sa] - 1 < s_demands[day][sa]:
                            valid = False; break
                    else:
                        if sb != '-' and sen_counts[day][sb] - 1 < s_demands[day][sb]:
                            valid = False; break
        if not valid: continue

        roster_arr[p1][d1], roster_arr[p2][d1] = s2_d1, s1_d1
        roster_arr[p1][d2], roster_arr[p2][d2] = s2_d2, s1_d2

        ok1, sft1 = eval_nurse(staff_info[p1], roster_arr[p1])
        if not ok1:
            roster_arr[p1][d1] = s1_d1; roster_arr[p2][d1] = s2_d1
            roster_arr[p1][d2] = s1_d2; roster_arr[p2][d2] = s2_d2
            continue
        ok2, sft2 = eval_nurse(staff_info[p2], roster_arr[p2])
        if not ok2:
            roster_arr[p1][d1] = s1_d1; roster_arr[p2][d1] = s2_d1
            roster_arr[p1][d2] = s1_d2; roster_arr[p2][d2] = s2_d2
            continue

        delta = (sft1 + sft2) - (nurse_soft[p1] + nurse_soft[p2])
        if delta < 0 or (T > 0 and random.random() < 2.71828 ** (-delta / T)):
            current_soft += delta
            nurse_soft[p1] = sft1
            nurse_soft[p2] = sft2
            if is_p1_sen != is_p2_sen:
                for day, sa, sb in [(d1, s1_d1, s2_d1), (d2, s1_d2, s2_d2)]:
                    if sa != sb:
                        if is_p1_sen:
                            if sa != '-': sen_counts[day][sa] -= 1
                            if sb != '-': sen_counts[day][sb] += 1
                        else:
                            if sb != '-': sen_counts[day][sb] -= 1
                            if sa != '-': sen_counts[day][sa] += 1
            if current_soft < best_soft:
                best_soft = current_soft
                best_roster = [list(r) for r in roster_arr]
            if current_soft <= target_cost:
                break
        else:
            roster_arr[p1][d1] = s1_d1; roster_arr[p2][d1] = s2_d1
            roster_arr[p1][d2] = s1_d2; roster_arr[p2][d2] = s2_d2

    chosen = roster_arr if current_soft <= best_soft else best_roster
    return {p['id']: ''.join(chosen[p['idx']]) for p in staff_info}

if __name__ == '__main__':
    inst_path = sys.argv[1]
    out_path = sys.argv[2]
    with open(inst_path) as f:
        inst = json.load(f)
    sol = solve_instance(inst, time_limit=50.0)
    with open(out_path, 'w') as f:
        json.dump(sol, f)
