import sys
import json, random, time, math

def solve(instance_data, time_limit=54.0):
    start_time = time.time()
    staff = instance_data['staff']
    demand = instance_data['demand']
    s_demand = instance_data['senior_demand']
    target_cost = instance_data['target_cost']
    N = len(staff)

    hist = [s['history'] for s in staff]
    is_senior = [s['senior'] for s in staff]
    min_shifts = [s['min_shifts'] for s in staff]
    max_shifts = [s['max_shifts'] for s in staff]
    leave_sets = [set(s['leave']) for s in staff]
    off_req_sets = [set(s['off_requests']) for s in staff]
    avoid_n = [s['avoid_nights'] for s in staff]

    S_MAP = {'-': 0, 'E': 1, 'L': 2, 'N': 3}
    INV_S = ['-', 'E', 'L', 'N']

    dem_arr = [[0, demand[d]['E'], demand[d]['L'], demand[d]['N']] for d in range(28)]
    sdem_arr = [[0, s_demand[d]['E'], s_demand[d]['L'], s_demand[d]['N']] for d in range(28)]

    def day_deficit(d, dc, src):
        v = 0
        for s in (1, 2, 3):
            c = dc[d][s]
            sc = src[d][s]
            req = dem_arr[d][s]
            sreq = sdem_arr[d][s]
            if c < req: v += req - c
            if sc < sreq: v += sreq - sc
        return v

    def transitions(prev_shift, work_run, night_run, off_needed, on_leave):
        options = ['-'] if on_leave else ['-', 'E', 'L', 'N']
        allowed = []
        for s in options:
            if off_needed > 0 and s != '-': continue
            if prev_shift == 'L' and s == 'E': continue
            if prev_shift == 'N' and s in ('E', 'L'): continue
            if s == '-':
                n_off = 1 if prev_shift == 'N' else (off_needed - 1 if off_needed > 0 else 0)
                allowed.append(('-', ('-', 0, 0, n_off)))
            elif s == 'N':
                if prev_shift == 'N':
                    if night_run + 1 <= 3 and work_run + 1 <= 5:
                        allowed.append(('N', ('N', work_run + 1, night_run + 1, 0)))
                else:
                    if work_run + 1 <= 5:
                        allowed.append(('N', ('N', work_run + 1, 1, 0)))
            else:
                if prev_shift != 'N' and work_run + 1 <= 5:
                    allowed.append((s, (s, work_run + 1, 0, 0)))
        return allowed

    def get_init(hist_str):
        wr = 0
        for c in reversed(hist_str):
            if c != '-': wr += 1
            else: break
        nr = 0
        for c in reversed(hist_str):
            if c == 'N': nr += 1
            else: break
        off_needed = 0
        if hist_str[-1] == 'N': pass
        elif hist_str[-2] == 'N': off_needed = 1
        return hist_str[-1], wr, nr, off_needed

    def solve_dp_person(s, shift_rewards, soft_cost_weight=1.0):
        h = s['history']
        leave_set = set(s['leave'])
        off_req = set(s['off_requests'])
        avoid = s['avoid_nights']
        min_s = s['min_shifts']
        max_s = s['max_shifts']
        
        init_ps, init_wr, init_nr, init_off = get_init(h)
        init_core = (init_ps, init_wr, init_nr, init_off)
        dp = {(init_core, False, 0, 0): (0.0, None, None)}
        all_layers = [dp]
        
        for day in range(28):
            new_dp = {}
            is_leave = (day in leave_set)
            is_off_req = (day in off_req)
            is_sat = (day in (5, 12, 19, 26))
            is_sun = (day in (6, 13, 20, 27))
            days_left = 27 - day
            rewards = shift_rewards[day]
            
            for (core, sat_work, wknds, wc), (obj, _, _) in dp.items():
                for shift, ncore in transitions(core[0], core[1], core[2], core[3], is_leave):
                    is_work = (shift != '-')
                    nwc = wc + (1 if is_work else 0)
                    if nwc > max_s or nwc + days_left < min_s: continue
                    
                    step_cost = 0.0
                    if is_work and is_off_req: step_cost += 10.0
                    if shift == 'N' and avoid: step_cost += 6.0
                    
                    nsat_work = sat_work
                    nwknds = wknds
                    if is_sat:
                        nsat_work = is_work
                    elif is_sun:
                        if sat_work or is_work:
                            nwknds += 1
                            if nwknds > 2: step_cost += 15.0
                        nsat_work = False
                        
                    if day > 0 and core[1] == 1 and shift == '-':
                        step_cost += 4.0
                        
                    step_obj = step_cost * soft_cost_weight - rewards.get(shift, 0.0)
                    n_obj = obj + step_obj
                    nst = (ncore, nsat_work, nwknds, nwc)
                    if nst not in new_dp or n_obj < new_dp[nst][0]:
                        new_dp[nst] = (n_obj, (core, sat_work, wknds, wc), shift)
            dp = new_dp
            all_layers.append(dp)
            
        best_st = min(dp, key=lambda st: dp[st][0])
        shifts = []
        curr = best_st
        for day in range(27, -1, -1):
            _, prev_st, shift = all_layers[day + 1][curr]
            shifts.append(shift)
            curr = prev_st
        shifts.reverse()
        return ''.join(shifts)

    def person_violations_and_cost(i, row):
        h = [S_MAP[c] for c in hist[i]]
        full = h + row
        hard_v = 0
        for d in leave_sets[i]:
            if row[d] != 0: hard_v += 1
        for t in range(34):
            s1, s2 = full[t], full[t+1]
            if s1 == 2 and s2 == 1: hard_v += 1
            elif s1 == 3 and (s2 == 1 or s2 == 2): hard_v += 1
        w = 0
        for c in full:
            if c != 0:
                w += 1
                if w > 5: hard_v += 1
            else:
                w = 0
        nr = 0
        for c in full:
            if c == 3:
                nr += 1
                if nr > 3: hard_v += 1
            else:
                nr = 0
        for t in range(35):
            if full[t] == 3 and (t + 1 == 35 or full[t+1] != 3):
                if t + 1 < 35 and full[t+1] != 0: hard_v += 1
                if t + 2 < 35 and full[t+2] != 0: hard_v += 1
        wc = sum(1 for c in row if c != 0)
        if wc < min_shifts[i]: hard_v += (min_shifts[i] - wc)
        elif wc > max_shifts[i]: hard_v += (wc - max_shifts[i])
        
        soft = 0
        for d in off_req_sets[i]:
            if row[d] != 0: soft += 10
        if avoid_n[i]:
            soft += 6 * sum(1 for c in row if c == 3)
        w_cnt = 0
        for sat, sun in [(5,6), (12,13), (19,20), (26,27)]:
            if row[sat] != 0 or row[sun] != 0: w_cnt += 1
        if w_cnt > 2: soft += (w_cnt - 2) * 15
        for d in range(27):
            if row[d] != 0 and full[7+d-1] == 0 and full[7+d+1] == 0:
                soft += 4
        return hard_v, soft

    # 1. Greedy DP initial solution
    roster_dict = {s['id']: '-' * 28 for s in staff}
    counts = [{ 'E': 0, 'L': 0, 'N': 0 } for _ in range(28)]
    sr_counts = [{ 'E': 0, 'L': 0, 'N': 0 } for _ in range(28)]
    
    for round in range(3):
        for person in staff:
            is_sr = person['senior']
            old_p = roster_dict[person['id']]
            for d in range(28):
                if old_p[d] != '-':
                    counts[d][old_p[d]] -= 1
                    if is_sr: sr_counts[d][old_p[d]] -= 1
            rewards = []
            for d in range(28):
                r = {}
                for s in ('E', 'L', 'N'):
                    reward = 0.0
                    gap = demand[d][s] - counts[d][s]
                    sgap = s_demand[d][s] - sr_counts[d][s] if is_sr else 0
                    if gap > 0: reward += 100.0 * gap
                    else: reward -= 20.0
                    if is_sr:
                        if sgap > 0: reward += 150.0 * sgap
                        else: reward -= 20.0
                    r[s] = reward
                rewards.append(r)
            new_p = solve_dp_person(person, rewards, soft_cost_weight=1.0)
            roster_dict[person['id']] = new_p
            for d in range(28):
                if new_p[d] != '-':
                    counts[d][new_p[d]] += 1
                    if is_sr: sr_counts[d][new_p[d]] += 1

    roster = [[S_MAP[roster_dict[staff[i]['id']][d]] for d in range(28)] for i in range(N)]
    p_hard = [0] * N
    p_soft = [0] * N
    for i in range(N):
        p_hard[i], p_soft[i] = person_violations_and_cost(i, roster[i])
        
    d_cnt = [[0, 0, 0, 0] for _ in range(28)]
    sr_d_cnt = [[0, 0, 0, 0] for _ in range(28)]
    for i in range(N):
        for d in range(28):
            s = roster[i][d]
            d_cnt[d][s] += 1
            if is_senior[i]: sr_d_cnt[d][s] += 1

    tot_hard = sum(p_hard)
    for d in range(28):
        tot_hard += day_deficit(d, d_cnt, sr_d_cnt)
    tot_soft = sum(p_soft)
    
    best_soft = tot_soft if tot_hard == 0 else 999999
    best_roster = [row[:] for row in roster]
    
    if tot_hard == 0 and tot_soft <= target_cost:
        return {staff[idx]['id']: ''.join(INV_S[cell] for cell in best_roster[idx]) for idx in range(N)}

    W_HARD = 100.0
    iteration = 0
    WEEKEND_DAYS = [5, 6, 12, 13, 19, 20, 26, 27]
    
    while time.time() - start_time < time_limit:
        iteration += 1
        T = random.uniform(2.5, 6.0)
        T_min = 0.01
        steps = 40000
        alpha = (T_min / T) ** (1.0 / steps)
        
        for step in range(steps):
            r = random.random()
            if r < 0.25:
                # Move 1: single cell
                i = random.randrange(N)
                d = random.randrange(28)
                s_old = roster[i][d]
                s_new = random.choice([0, 1, 2, 3])
                if s_new == s_old: continue
                
                roster[i][d] = s_new
                new_h, new_s = person_violations_and_cost(i, roster[i])
                
                old_d_v = day_deficit(d, d_cnt, sr_d_cnt)
                d_cnt[d][s_old] -= 1
                d_cnt[d][s_new] += 1
                if is_senior[i]:
                    sr_d_cnt[d][s_old] -= 1
                    sr_d_cnt[d][s_new] += 1
                new_d_v = day_deficit(d, d_cnt, sr_d_cnt)
                dem_delta = new_d_v - old_d_v
                
                delta_hard = (new_h - p_hard[i]) + dem_delta
                delta_soft = new_s - p_soft[i]
                delta_energy = W_HARD * delta_hard + delta_soft
                
                if delta_energy < 0 or random.random() < math.exp(-delta_energy / T):
                    p_hard[i] = new_h
                    p_soft[i] = new_s
                    tot_hard += delta_hard
                    tot_soft += delta_soft
                    if tot_hard == 0 and tot_soft < best_soft:
                        best_soft = tot_soft
                        best_roster = [row[:] for row in roster]
                        print(f"[{time.time()-start_time:.1f}s] Best soft = {best_soft}")
                        if best_soft <= target_cost:
                            return {staff[idx]['id']: ''.join(INV_S[cell] for cell in best_roster[idx]) for idx in range(N)}
                else:
                    roster[i][d] = s_old
                    d_cnt[d][s_old] += 1
                    d_cnt[d][s_new] -= 1
                    if is_senior[i]:
                        sr_d_cnt[d][s_old] += 1
                        sr_d_cnt[d][s_new] -= 1
                    
            elif r < 0.55:
                # Move 2: swap two people on same day
                i = random.randrange(N)
                j = random.randrange(N)
                if i == j: continue
                d = random.randrange(28)
                s_i = roster[i][d]
                s_j = roster[j][d]
                if s_i == s_j: continue
                
                roster[i][d] = s_j
                roster[j][d] = s_i
                new_h_i, new_s_i = person_violations_and_cost(i, roster[i])
                new_h_j, new_s_j = person_violations_and_cost(j, roster[j])
                
                dem_delta = 0
                if is_senior[i] != is_senior[j]:
                    old_d_v = day_deficit(d, d_cnt, sr_d_cnt)
                    if is_senior[i]:
                        sr_d_cnt[d][s_i] -= 1
                        sr_d_cnt[d][s_j] += 1
                    else:
                        sr_d_cnt[d][s_j] -= 1
                        sr_d_cnt[d][s_i] += 1
                    new_d_v = day_deficit(d, d_cnt, sr_d_cnt)
                    dem_delta = new_d_v - old_d_v
                            
                delta_hard = (new_h_i - p_hard[i]) + (new_h_j - p_hard[j]) + dem_delta
                delta_soft = (new_s_i - p_soft[i]) + (new_s_j - p_soft[j])
                delta_energy = W_HARD * delta_hard + delta_soft
                
                if delta_energy < 0 or random.random() < math.exp(-delta_energy / T):
                    p_hard[i] = new_h_i
                    p_soft[i] = new_s_i
                    p_hard[j] = new_h_j
                    p_soft[j] = new_s_j
                    tot_hard += delta_hard
                    tot_soft += delta_soft
                    if tot_hard == 0 and tot_soft < best_soft:
                        best_soft = tot_soft
                        best_roster = [row[:] for row in roster]
                        print(f"[{time.time()-start_time:.1f}s] Best soft = {best_soft}")
                        if best_soft <= target_cost:
                            return {staff[idx]['id']: ''.join(INV_S[cell] for cell in best_roster[idx]) for idx in range(N)}
                else:
                    roster[i][d] = s_i
                    roster[j][d] = s_j
                    if is_senior[i] != is_senior[j]:
                        if is_senior[i]:
                            sr_d_cnt[d][s_i] += 1
                            sr_d_cnt[d][s_j] -= 1
                        else:
                            sr_d_cnt[d][s_j] += 1
                            sr_d_cnt[d][s_i] -= 1
            else:
                # Move 3: shift move within person i between two days d1 and d2
                i = random.randrange(N)
                # 30% chance to specifically target weekend vs weekday swap
                if random.random() < 0.3:
                    d1 = random.choice(WEEKEND_DAYS)
                    d2 = random.randrange(28)
                else:
                    d1 = random.randrange(28)
                    d2 = random.randrange(28)
                if d1 == d2: continue
                s1 = roster[i][d1]
                s2 = roster[i][d2]
                if s1 == s2: continue
                
                roster[i][d1] = s2
                roster[i][d2] = s1
                new_h, new_s = person_violations_and_cost(i, roster[i])
                
                old_d1_v = day_deficit(d1, d_cnt, sr_d_cnt)
                old_d2_v = day_deficit(d2, d_cnt, sr_d_cnt)
                
                d_cnt[d1][s1] -= 1
                d_cnt[d1][s2] += 1
                d_cnt[d2][s2] -= 1
                d_cnt[d2][s1] += 1
                if is_senior[i]:
                    sr_d_cnt[d1][s1] -= 1
                    sr_d_cnt[d1][s2] += 1
                    sr_d_cnt[d2][s2] -= 1
                    sr_d_cnt[d2][s1] += 1
                    
                new_d1_v = day_deficit(d1, d_cnt, sr_d_cnt)
                new_d2_v = day_deficit(d2, d_cnt, sr_d_cnt)
                dem_delta = (new_d1_v - old_d1_v) + (new_d2_v - old_d2_v)
                
                delta_hard = (new_h - p_hard[i]) + dem_delta
                delta_soft = new_s - p_soft[i]
                delta_energy = W_HARD * delta_hard + delta_soft
                
                if delta_energy < 0 or random.random() < math.exp(-delta_energy / T):
                    p_hard[i] = new_h
                    p_soft[i] = new_s
                    tot_hard += delta_hard
                    tot_soft += delta_soft
                    if tot_hard == 0 and tot_soft < best_soft:
                        best_soft = tot_soft
                        best_roster = [row[:] for row in roster]
                        print(f"[{time.time()-start_time:.1f}s] Best soft = {best_soft}")
                        if best_soft <= target_cost:
                            return {staff[idx]['id']: ''.join(INV_S[cell] for cell in best_roster[idx]) for idx in range(N)}
                else:
                    roster[i][d1] = s1
                    roster[i][d2] = s2
                    d_cnt[d1][s1] += 1
                    d_cnt[d1][s2] -= 1
                    d_cnt[d2][s2] += 1
                    d_cnt[d2][s1] -= 1
                    if is_senior[i]:
                        sr_d_cnt[d1][s1] += 1
                        sr_d_cnt[d1][s2] -= 1
                        sr_d_cnt[d2][s2] += 1
                        sr_d_cnt[d2][s1] -= 1
            T *= alpha

    return {staff[idx]['id']: ''.join(INV_S[cell] for cell in best_roster[idx]) for idx in range(N)}


    d1 = json.load(f)


def main():
    if len(sys.argv) < 3:
        sys.exit(1)
    instance_path = sys.argv[1]
    output_path = sys.argv[2]
    
    with open(instance_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        
    result = solve(data, time_limit=54.0)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2)

if __name__ == '__main__':
    main()
