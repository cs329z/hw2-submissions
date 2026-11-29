#!/usr/bin/env python3
"""
Hospital Ward Roster Solver
Reads a staffing instance JSON and writes a roster satisfying all hard rules
and achieving soft cost <= target_cost.
"""

import sys
import json
import random
import time
import math


def get_initial_state(history):
    prev_shift = history[-1]
    work_streak = 0
    for ch in reversed(history):
        if ch != '-':
            work_streak += 1
        else:
            break
    night_streak = 0
    for ch in reversed(history):
        if ch == 'N':
            night_streak += 1
        else:
            break
    night_rest_due = 1 if (len(history) >= 2 and history[-2] == 'N' and history[-1] == '-') else 0
    return (prev_shift, work_streak, night_streak, night_rest_due)


def solve_staff_dp(p, shift_cost):
    leave_set = set(p['leave'])
    history = p['history']
    init_pst = get_initial_state(history)
    min_s = p['min_shifts']
    max_s = p['max_shifts']

    dp = { (init_pst, 0, 0, 0): 0.0 }
    backtrack = []

    for day in range(28):
        new_dp = {}
        bt_day = {}
        is_sat = (day in (5, 12, 19, 26))
        is_sun = (day in (6, 13, 20, 27))
        shifts = ('-',) if day in leave_set else ('-', 'E', 'L', 'N')
        day_costs = shift_cost[day]

        for (pst, sc, wc, sat_w), cost in dp.items():
            prev_s, ws, ns, nrd = pst
            for s in shifts:
                if s == '-':
                    npst = ('-', 0, 0, 1 if prev_s == 'N' else max(0, nrd - 1))
                    nsc = sc
                    iso_cost = 4.0 if (ws == 1 and day <= 26) else 0.0
                else:
                    if nrd > 0 or ws >= 5:
                        continue
                    if prev_s == 'L' and s == 'E':
                        continue
                    if prev_s == 'N' and s in ('E', 'L'):
                        continue
                    if s == 'N':
                        if ns >= 3:
                            continue
                        npst = ('N', ws + 1, ns + 1, 0)
                    else:
                        npst = (s, ws + 1, 0, 0)
                    nsc = sc + 1
                    if nsc > max_s:
                        continue
                    iso_cost = 0.0

                if is_sat:
                    nsat_w = 1 if s != '-' else 0
                    nwc = wc
                elif is_sun:
                    nsat_w = 0
                    nwc = wc + (1 if (sat_w or s != '-') else 0)
                else:
                    nsat_w = 0
                    nwc = wc

                wc_pen = 15.0 * max(0, nwc - 2) if day == 27 else 0.0
                c = cost + day_costs[s] + iso_cost + wc_pen
                key = (npst, nsc, nwc, nsat_w)
                if key not in new_dp or c < new_dp[key]:
                    new_dp[key] = c
                    bt_day[key] = ((pst, sc, wc, sat_w), s)
        dp = new_dp
        backtrack.append(bt_day)

    best_c = float('inf')
    best_k = None
    for k, c in dp.items():
        if k[1] >= min_s and c < best_c:
            best_c = c
            best_k = k

    if best_k is None:
        return None, float('inf')

    sched = []
    curr = best_k
    for day in range(27, -1, -1):
        prev_k, s = backtrack[day][curr]
        sched.append(s)
        curr = prev_k
    sched.reverse()
    return ''.join(sched), best_c


def solve_instance(inst, max_time=54.0):
    t0 = time.time()
    staff = inst['staff']
    demand = inst['demand']
    senior_demand = inst['senior_demand']
    target_cost = inst['target_cost']
    N_staff = len(staff)
    days = inst.get('days', 28)

    histories = [p['history'] for p in staff]
    leave_sets = [set(p['leave']) for p in staff]
    min_shifts = [p['min_shifts'] for p in staff]
    max_shifts = [p['max_shifts'] for p in staff]
    off_req_sets = [set(p['off_requests']) for p in staff]
    avoid_nights = [p['avoid_nights'] for p in staff]
    is_senior = [p['senior'] for p in staff]

    shift_chars = ['-', 'E', 'L', 'N']
    shift_to_idx = {'-': 0, 'E': 1, 'L': 2, 'N': 3}

    dem = [[0] * 4 for _ in range(days)]
    sen_dem = [[0] * 4 for _ in range(days)]
    for d in range(days):
        for s, s_idx in [('E', 1), ('L', 2), ('N', 3)]:
            dem[d][s_idx] = demand[d][s]
            sen_dem[d][s_idx] = senior_demand[d][s]

    base_costs = {}
    for p in staff:
        pid = p['id']
        off_req = set(p['off_requests'])
        avoid_n = p['avoid_nights']
        costs = [{'-': 0.0, 'E': 0.0, 'L': 0.0, 'N': 0.0} for _ in range(days)]
        for d in range(days):
            if d in off_req:
                for s in ('E', 'L', 'N'):
                    costs[d][s] += 10.0
            if avoid_n:
                costs[d]['N'] += 6.0
        base_costs[pid] = costs

    cov = [[0] * 4 for _ in range(days)]
    sen_cov = [[0] * 4 for _ in range(days)]
    roster = [['-'] * days for _ in range(N_staff)]

    # PHASE 1: Coordinate Descent DP to reach 100% hard feasibility
    mult_dem = [[35.0] * 4 for _ in range(days)]
    mult_sen = [[35.0] * 4 for _ in range(days)]

    best_feasible_roster = None
    best_feasible_cost = float('inf')

    for it in range(12):
        order = list(range(N_staff))
        random.shuffle(order)
        for p in order:
            pid = staff[p]['id']
            for d in range(days):
                sh_idx = shift_to_idx[roster[p][d]]
                cov[d][sh_idx] -= 1
                if is_senior[p]:
                    sen_cov[d][sh_idx] -= 1
            sc = []
            for d in range(days):
                d_dict = {'-': 0.0}
                for s in ('E', 'L', 'N'):
                    s_idx = shift_to_idx[s]
                    val = base_costs[pid][d][s]
                    if cov[d][s_idx] < dem[d][s_idx]:
                        val -= mult_dem[d][s_idx]
                    else:
                        val += 20.0
                    if is_senior[p]:
                        if sen_cov[d][s_idx] < sen_dem[d][s_idx]:
                            val -= mult_sen[d][s_idx]
                        else:
                            val += 15.0
                    d_dict[s] = val
                sc.append(d_dict)
            new_sched, _ = solve_staff_dp(staff[p], sc)
            if new_sched is not None:
                roster[p] = list(new_sched)
            for d in range(days):
                sh_idx = shift_to_idx[roster[p][d]]
                cov[d][sh_idx] += 1
                if is_senior[p]:
                    sen_cov[d][sh_idx] += 1

        def_d = sum(max(0, dem[d][s] - cov[d][s]) for d in range(days) for s in (1, 2, 3))
        def_s = sum(max(0, sen_dem[d][s] - sen_cov[d][s]) for d in range(days) for s in (1, 2, 3))
        if def_d == 0 and def_s == 0:
            break

        for d in range(days):
            for s_idx in (1, 2, 3):
                if cov[d][s_idx] < dem[d][s_idx]:
                    mult_dem[d][s_idx] += 15.0 * (dem[d][s_idx] - cov[d][s_idx])
                else:
                    mult_dem[d][s_idx] = max(15.0, mult_dem[d][s_idx] - 2.0)
                if sen_cov[d][s_idx] < sen_dem[d][s_idx]:
                    mult_sen[d][s_idx] += 15.0 * (sen_dem[d][s_idx] - sen_cov[d][s_idx])
                else:
                    mult_sen[d][s_idx] = max(15.0, mult_sen[d][s_idx] - 2.0)

    def get_staff_viols(p):
        full = list(histories[p]) + roster[p]
        viol = 0
        for d in leave_sets[p]:
            if roster[p][d] != '-':
                viol += 1
        for i in range(len(full) - 1):
            s1, s2 = full[i], full[i + 1]
            if s1 == 'L' and s2 == 'E':
                viol += 1
            elif s1 == 'N' and s2 in ('E', 'L'):
                viol += 1
        streak = 0
        for ch in full:
            if ch != '-':
                streak += 1
                if streak > 5:
                    viol += 1
            else:
                streak = 0
        n_streak = 0
        for ch in full:
            if ch == 'N':
                n_streak += 1
                if n_streak > 3:
                    viol += 1
            else:
                n_streak = 0
        for idx in range(len(full)):
            if full[idx] == 'N':
                if idx + 1 < len(full) and full[idx + 1] != 'N':
                    if full[idx + 1] != '-':
                        viol += 1
                    if idx + 2 < len(full) and full[idx + 2] != '-':
                        viol += 1
        shifts_worked = sum(1 for ch in roster[p] if ch != '-')
        if shifts_worked < min_shifts[p]:
            viol += (min_shifts[p] - shifts_worked)
        elif shifts_worked > max_shifts[p]:
            viol += (shifts_worked - max_shifts[p])
        return viol

    def get_staff_soft(p):
        sched = roster[p]
        cost = 0
        for d in off_req_sets[p]:
            if sched[d] != '-':
                cost += 10
        if avoid_nights[p]:
            for ch in sched:
                if ch == 'N':
                    cost += 6
        weekends = 0
        for sa, su in [(5, 6), (12, 13), (19, 20), (26, 27)]:
            if sched[sa] != '-' or sched[su] != '-':
                weekends += 1
        if weekends > 2:
            cost += 15 * (weekends - 2)
        full = list(histories[p]) + sched
        for d in range(27):
            idx = d + 7
            if full[idx] != '-':
                if full[idx - 1] == '-' and full[idx + 1] == '-':
                    cost += 4
        return cost

    def get_demand_viols():
        viol = 0
        for d in range(days):
            for s_idx in (1, 2, 3):
                if cov[d][s_idx] < dem[d][s_idx]:
                    viol += (dem[d][s_idx] - cov[d][s_idx])
                if sen_cov[d][s_idx] < sen_dem[d][s_idx]:
                    viol += (sen_dem[d][s_idx] - sen_cov[d][s_idx])
        return viol

    staff_viols = [get_staff_viols(p) for p in range(N_staff)]
    staff_soft = [get_staff_soft(p) for p in range(N_staff)]
    total_hard = sum(staff_viols) + get_demand_viols()
    total_soft = sum(staff_soft)

    if total_hard == 0:
        best_feasible_cost = total_soft
        best_feasible_roster = {staff[i]['id']: ''.join(roster[i]) for i in range(N_staff)}
        best_overall_roster = [list(roster[i]) for i in range(N_staff)]
        if total_soft <= target_cost:
            return best_feasible_roster
    else:
        best_overall_roster = None

    # PHASE 2: Cyclic Annealing Local Search
    W_hard = 200.0
    cycle_len = 20000
    T_max = 3.5
    T_min = 0.2
    iteration = 0

    while time.time() - t0 < max_time:
        iteration += 1
        cycle_pos = (iteration % cycle_len) / cycle_len
        T = T_max * ((T_min / T_max) ** cycle_pos)

        if iteration % cycle_len == 0 and best_overall_roster is not None:
            if random.random() < 0.6:
                roster = [list(best_overall_roster[i]) for i in range(N_staff)]
                cov = [[0] * 4 for _ in range(days)]
                sen_cov = [[0] * 4 for _ in range(days)]
                for p in range(N_staff):
                    for d in range(days):
                        s_idx = shift_to_idx[roster[p][d]]
                        cov[d][s_idx] += 1
                        if is_senior[p]:
                            sen_cov[d][s_idx] += 1
                staff_viols = [get_staff_viols(p) for p in range(N_staff)]
                staff_soft = [get_staff_soft(p) for p in range(N_staff)]
                total_hard = sum(staff_viols) + get_demand_viols()
                total_soft = sum(staff_soft)

        target_p1 = None
        target_p = None
        move_kind = random.choice([1, 2, 2, 3, 4])

        if random.random() < 0.40:
            flaw_kind = random.choice(['avoid_n', 'off_req', 'wk', 'iso'])
            if flaw_kind == 'avoid_n':
                cands = [p for p in range(N_staff) if avoid_nights[p] and 'N' in roster[p]]
                if cands:
                    p1 = random.choice(cands)
                    n_days = [d for d in range(days) if roster[p1][d] == 'N']
                    d = random.choice(n_days)
                    other_cands = [p for p in range(N_staff) if not avoid_nights[p] and roster[p][d] != 'N']
                    if other_cands:
                        p2 = random.choice(other_cands)
                        move_kind = 2
                        target_p1, target_p2, target_d = p1, p2, d
                    else:
                        move_kind = 1
                        target_p, target_d = p1, d
            elif flaw_kind == 'off_req':
                cands = [(p, d) for p in range(N_staff) for d in off_req_sets[p] if roster[p][d] != '-']
                if cands:
                    p1, d = random.choice(cands)
                    other_cands = [p for p in range(N_staff) if roster[p][d] == '-' and d not in off_req_sets[p] and d not in leave_sets[p]]
                    if other_cands:
                        p2 = random.choice(other_cands)
                        move_kind = 2
                        target_p1, target_p2, target_d = p1, p2, d
                    else:
                        move_kind = 1
                        target_p, target_d = p1, d
            elif flaw_kind == 'wk':
                cands = [p for p in range(N_staff) if sum(1 for sa, su in [(5, 6), (12, 13), (19, 20), (26, 27)] if roster[p][sa] != '-' or roster[p][su] != '-') > 2]
                if cands:
                    p1 = random.choice(cands)
                    w_cands = [(sa, su) for sa, su in [(5, 6), (12, 13), (19, 20), (26, 27)] if roster[p1][sa] != '-' or roster[p1][su] != '-']
                    sa, su = random.choice(w_cands)
                    low_w_cands = [p for p in range(N_staff) if p != p1 and is_senior[p] == is_senior[p1] and roster[p][sa] == '-' and roster[p][su] == '-']
                    if low_w_cands:
                        p2 = random.choice(low_w_cands)
                        move_kind = 4
                        target_p1, target_p2, target_sa, target_su = p1, p2, sa, su
            else: # iso
                cands = []
                for p in range(N_staff):
                    full = list(histories[p]) + roster[p]
                    for d in range(27):
                        idx = d + 7
                        if full[idx] != '-' and full[idx - 1] == '-' and full[idx + 1] == '-':
                            cands.append((p, d))
                if cands:
                    p, d = random.choice(cands)
                    move_kind = 1
                    target_p, target_d = p, (d if random.random() < 0.5 else d + 1)

        if move_kind == 1:
            if target_p is not None:
                p, d = target_p, target_d
            else:
                p = random.randrange(N_staff)
                d = random.randrange(days)

            old_s = roster[p][d]
            old_s_idx = shift_to_idx[old_s]

            if d in leave_sets[p]:
                new_s_idx = 0
            elif d in off_req_sets[p] and random.random() < 0.8:
                new_s_idx = 0
            elif avoid_nights[p]:
                new_s_idx = random.choice([0, 1, 2])
            else:
                new_s_idx = random.randrange(4)
            new_s = shift_chars[new_s_idx]
            if new_s == old_s:
                continue

            old_dem_viol = 0
            new_dem_viol = 0
            for s_i in (old_s_idx, new_s_idx):
                if s_i != 0:
                    if cov[d][s_i] < dem[d][s_i]:
                        old_dem_viol += (dem[d][s_i] - cov[d][s_i])
                    if is_senior[p] and sen_cov[d][s_i] < sen_dem[d][s_i]:
                        old_dem_viol += (sen_dem[d][s_i] - sen_cov[d][s_i])

            roster[p][d] = new_s
            cov[d][old_s_idx] -= 1
            cov[d][new_s_idx] += 1
            if is_senior[p]:
                sen_cov[d][old_s_idx] -= 1
                sen_cov[d][new_s_idx] += 1

            for s_i in (old_s_idx, new_s_idx):
                if s_i != 0:
                    if cov[d][s_i] < dem[d][s_i]:
                        new_dem_viol += (dem[d][s_i] - cov[d][s_i])
                    if is_senior[p] and sen_cov[d][s_i] < sen_dem[d][s_i]:
                        new_dem_viol += (sen_dem[d][s_i] - sen_cov[d][s_i])

            delta_dem = new_dem_viol - old_dem_viol
            new_staff_viol = get_staff_viols(p)
            delta_staff_viol = new_staff_viol - staff_viols[p]
            delta_hard = delta_dem + delta_staff_viol

            new_staff_soft = get_staff_soft(p)
            delta_soft = new_staff_soft - staff_soft[p]

            delta_E = W_hard * delta_hard + delta_soft
            if delta_E <= 0 or random.random() < math.exp(-delta_E / T):
                staff_viols[p] = new_staff_viol
                staff_soft[p] = new_staff_soft
                total_hard += delta_hard
                total_soft += delta_soft
                if total_hard == 0 and total_soft < best_feasible_cost:
                    best_feasible_cost = total_soft
                    best_feasible_roster = {staff[i]['id']: ''.join(roster[i]) for i in range(N_staff)}
                    best_overall_roster = [list(roster[i]) for i in range(N_staff)]
                    if total_soft <= target_cost:
                        return best_feasible_roster
            else:
                roster[p][d] = old_s
                cov[d][old_s_idx] += 1
                cov[d][new_s_idx] -= 1
                if is_senior[p]:
                    sen_cov[d][old_s_idx] += 1
                    sen_cov[d][new_s_idx] -= 1

        elif move_kind == 2:
            if target_p1 is not None:
                p1, p2, d = target_p1, target_p2, target_d
            else:
                d = random.randrange(days)
                p1 = random.randrange(N_staff)
                p2 = random.randrange(N_staff)
            if p1 == p2:
                continue
            s1 = roster[p1][d]
            s2 = roster[p2][d]
            if s1 == s2:
                continue
            s1_idx = shift_to_idx[s1]
            s2_idx = shift_to_idx[s2]

            delta_dem = 0
            if is_senior[p1] != is_senior[p2]:
                old_sen_dem_viol = 0
                for s_i in (s1_idx, s2_idx):
                    if s_i != 0 and sen_cov[d][s_i] < sen_dem[d][s_i]:
                        old_sen_dem_viol += (sen_dem[d][s_i] - sen_cov[d][s_i])
                if is_senior[p1]:
                    sen_cov[d][s1_idx] -= 1
                    sen_cov[d][s2_idx] += 1
                else:
                    sen_cov[d][s2_idx] -= 1
                    sen_cov[d][s1_idx] += 1
                new_sen_dem_viol = 0
                for s_i in (s1_idx, s2_idx):
                    if s_i != 0 and sen_cov[d][s_i] < sen_dem[d][s_i]:
                        new_sen_dem_viol += (sen_dem[d][s_i] - sen_cov[d][s_i])
                delta_dem = new_sen_dem_viol - old_sen_dem_viol

            roster[p1][d] = s2
            roster[p2][d] = s1

            new_v1 = get_staff_viols(p1)
            new_v2 = get_staff_viols(p2)
            delta_staff_viol = (new_v1 - staff_viols[p1]) + (new_v2 - staff_viols[p2])
            delta_hard = delta_dem + delta_staff_viol

            new_s1 = get_staff_soft(p1)
            new_s2 = get_staff_soft(p2)
            delta_soft = (new_s1 - staff_soft[p1]) + (new_s2 - staff_soft[p2])

            delta_E = W_hard * delta_hard + delta_soft
            if delta_E <= 0 or random.random() < math.exp(-delta_E / T):
                staff_viols[p1] = new_v1
                staff_viols[p2] = new_v2
                staff_soft[p1] = new_s1
                staff_soft[p2] = new_s2
                total_hard += delta_hard
                total_soft += delta_soft
                if total_hard == 0 and total_soft < best_feasible_cost:
                    best_feasible_cost = total_soft
                    best_feasible_roster = {staff[i]['id']: ''.join(roster[i]) for i in range(N_staff)}
                    best_overall_roster = [list(roster[i]) for i in range(N_staff)]
                    if total_soft <= target_cost:
                        return best_feasible_roster
            else:
                roster[p1][d] = s1
                roster[p2][d] = s2
                if is_senior[p1] != is_senior[p2]:
                    if is_senior[p1]:
                        sen_cov[d][s1_idx] += 1
                        sen_cov[d][s2_idx] -= 1
                    else:
                        sen_cov[d][s2_idx] += 1
                        sen_cov[d][s1_idx] -= 1

        elif move_kind == 3:
            d1 = random.randrange(days - 1)
            d2 = d1 + 1
            p1 = random.randrange(N_staff)
            p2 = random.randrange(N_staff)
            if p1 == p2 or is_senior[p1] != is_senior[p2]:
                continue
            s1_a, s1_b = roster[p1][d1], roster[p1][d2]
            s2_a, s2_b = roster[p2][d1], roster[p2][d2]
            if (s1_a, s1_b) == (s2_a, s2_b):
                continue
            roster[p1][d1], roster[p1][d2] = s2_a, s2_b
            roster[p2][d1], roster[p2][d2] = s1_a, s1_b

            new_v1 = get_staff_viols(p1)
            new_v2 = get_staff_viols(p2)
            delta_hard = (new_v1 - staff_viols[p1]) + (new_v2 - staff_viols[p2])

            new_s1 = get_staff_soft(p1)
            new_s2 = get_staff_soft(p2)
            delta_soft = (new_s1 - staff_soft[p1]) + (new_s2 - staff_soft[p2])

            delta_E = W_hard * delta_hard + delta_soft
            if delta_E <= 0 or random.random() < math.exp(-delta_E / T):
                staff_viols[p1] = new_v1
                staff_viols[p2] = new_v2
                staff_soft[p1] = new_s1
                staff_soft[p2] = new_s2
                total_hard += delta_hard
                total_soft += delta_soft
                if total_hard == 0 and total_soft < best_feasible_cost:
                    best_feasible_cost = total_soft
                    best_feasible_roster = {staff[i]['id']: ''.join(roster[i]) for i in range(N_staff)}
                    best_overall_roster = [list(roster[i]) for i in range(N_staff)]
                    if total_soft <= target_cost:
                        return best_feasible_roster
            else:
                roster[p1][d1], roster[p1][d2] = s1_a, s1_b
                roster[p2][d1], roster[p2][d2] = s2_a, s2_b

        elif move_kind == 4:
            if target_p1 is not None and 'target_sa' in locals():
                p1, p2, sa, su = target_p1, target_p2, target_sa, target_su
            else:
                sa, su = random.choice([(5, 6), (12, 13), (19, 20), (26, 27)])
                p1 = random.randrange(N_staff)
                p2 = random.randrange(N_staff)
            if p1 == p2 or is_senior[p1] != is_senior[p2]:
                continue
            s1_sa, s1_su = roster[p1][sa], roster[p1][su]
            s2_sa, s2_su = roster[p2][sa], roster[p2][su]
            if (s1_sa, s1_su) == (s2_sa, s2_su):
                continue
            roster[p1][sa], roster[p1][su] = s2_sa, s2_su
            roster[p2][sa], roster[p2][su] = s1_sa, s1_su

            new_v1 = get_staff_viols(p1)
            new_v2 = get_staff_viols(p2)
            delta_hard = (new_v1 - staff_viols[p1]) + (new_v2 - staff_viols[p2])

            new_s1 = get_staff_soft(p1)
            new_s2 = get_staff_soft(p2)
            delta_soft = (new_s1 - staff_soft[p1]) + (new_s2 - staff_soft[p2])

            delta_E = W_hard * delta_hard + delta_soft
            if delta_E <= 0 or random.random() < math.exp(-delta_E / T):
                staff_viols[p1] = new_v1
                staff_viols[p2] = new_v2
                staff_soft[p1] = new_s1
                staff_soft[p2] = new_s2
                total_hard += delta_hard
                total_soft += delta_soft
                if total_hard == 0 and total_soft < best_feasible_cost:
                    best_feasible_cost = total_soft
                    best_feasible_roster = {staff[i]['id']: ''.join(roster[i]) for i in range(N_staff)}
                    best_overall_roster = [list(roster[i]) for i in range(N_staff)]
                    if total_soft <= target_cost:
                        return best_feasible_roster
            else:
                roster[p1][sa], roster[p1][su] = s1_sa, s1_su
                roster[p2][sa], roster[p2][su] = s2_sa, s2_su

    return best_feasible_roster


def main():
    if len(sys.argv) < 3:
        sys.exit(1)

    instance_file = sys.argv[1]
    output_file = sys.argv[2]

    with open(instance_file, 'r', encoding='utf-8') as f:
        inst = json.load(f)

    roster = solve_instance(inst, max_time=54.0)

    if roster is None:
        sys.exit(1)

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(roster, f)

    sys.exit(0)


if __name__ == '__main__':
    main()
