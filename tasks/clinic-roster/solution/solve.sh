#!/bin/bash
# Oracle: coverage prices, then simulated annealing; stops once the cost reaches target_cost.
cat > /app/roster.py <<'PYEOF'
"""Reference roster solver: coverage prices, then simulated annealing over the whole roster.
Every person's exact best row given the others comes from dynamic programming. Price phase
(first PRICE of the time cap): each shift of each day has a price that rises while it is
short and falls while it is over-covered; in rounds, everyone takes their best row at the
current prices; the best feasible roster seen is kept. Annealing then starts from it (or,
if none was found, from where the price phase ended, replaced by a fresh roster of best
rows every RESTART s until one is feasible).
Hard rules are penalties whose weight grows while the roster is infeasible. Moves: change
one cell, swap 1-7 days between two people, and (when cold) replace one person's row by
their best row. The temperature falls to 0.3; the run stops once the cost reaches
target_cost. The last POLISH s polish the best roster with best rows.
Usage: python3 -I -S roster.py INSTANCE.json OUT.json"""
import json
import math
import random
import re
import sys
import time

TIME_CAP = 50.0  # seconds for the whole run (the verifier allows 60)
RESTART = 2.0  # seconds without a feasible roster before a fresh start
POLISH = 2.0  # seconds kept at the end for the polish
PRICE = 0.15  # share of the time cap for the price phase
T0_WARM = 0.8  # start temperature when the price phase found a feasible roster
H = 7  # history days in front of every row
SHIFTS = 'ELN'
IDX = {'E': 0, 'L': 1, 'N': 2}
INF = float('inf')
HARD_RES = [(re.compile(r'(?=[ELN]{6})'), 2),  # more than 5 days in a row
            (re.compile(r'(?=NNNN)'), 4),  # more than 3 nights in a row
            (re.compile(r'(?=N-[ELN])'), 5),  # work on day 2 after a night run
            (re.compile(r'LE|NE|NL'), 6)]  # less than 11 h rest
RE_ISO = re.compile(r'(?=-[ELN]-)')


def best_row(hist, cost, mn, mx):
    """Exact DP over one person's days. cost[d][k] is the price of shift k (1=E, 2=L, 3=N)
    on day d (INF = forbidden); isolated days (4) and weekends beyond the second (15) are
    added here. Every personal hard rule holds and the shift count is in [mn, mx].
    Returns the cheapest row, or None."""
    a = hist[-1]
    run = len(hist) - len(hist.rstrip('ELN'))
    nights = len(hist) - len(hist.rstrip('N'))
    # state: (last shift, work run, night run, yesterday ended a night run, weekends worked)
    # -> vector indexed by the number of shifts so far
    layer = {(a, min(run, 5), min(nights, 3), a == '-' and hist[-2] == 'N', 0): [0] + [INF] * mx}
    layers = [layer]

    def steps(state, d):
        """Yield (shift, extra cost, next state) for every legal choice on day d."""
        a, run, nights, post, wk = state
        yield '-', (4 if a != '-' and run == 1 and d > 0 else 0), ('-', 0, 0, a == 'N', wk)
        if post or run >= 5:
            return
        for k, ch in ((1, 'E'), (2, 'L'), (3, 'N')):
            nn = nights + 1 if ch == 'N' else 0
            c = cost[d][k]
            if (a == 'L' and ch == 'E') or (a == 'N' and ch != 'N') or nn > 3 or c == INF:
                continue
            w2 = wk
            if d % 7 == 5 or (d % 7 == 6 and a == '-'):  # first worked day of a weekend
                if wk >= 2:
                    c += 15
                else:
                    w2 = wk + 1
            yield ch, c, (ch, run + 1, nn, False, w2)

    for d in range(len(cost)):
        nxt = {}
        for st, vec in layer.items():
            for ch, c, ns in steps(st, d):
                v = [x + c for x in vec] if ch == '-' else [INF] + [x + c for x in vec[:-1]]
                old = nxt.get(ns)
                nxt[ns] = v if old is None else [x if x < y else y for x, y in zip(old, v)]
        layer = nxt
        layers.append(layer)
    best, st, n = min(((vec[n], st, n) for st, vec in layer.items()
                       for n in range(mn, mx + 1)), default=(INF, None, 0))
    if best == INF:
        return None
    # walk back from the last day: on each day find a state of the previous layer whose
    # value plus the step cost gives the current value; that step is the shift of the day
    out = []
    for d in range(len(cost) - 1, -1, -1):
        m = n - (st[0] != '-')  # shifts worked before day d
        for pst, vec in layers[d].items():
            if any(ns == st and vec[m] + c == best for _, c, ns in steps(pst, d)):
                break
        out.append(st[0])
        st, n, best = pst, m, vec[m]
    return ''.join(reversed(out))


def solve(inst, target, seed=1, time_cap=TIME_CAP):
    t0 = time.time()
    D, staff = inst['days'], inst['staff']
    P = len(staff)
    dem = [[inst['demand'][d][s] for s in SHIFTS] for d in range(D)]
    sdem = [[inst['senior_demand'][d][s] for s in SHIFTS] for d in range(D)]
    senior = [bool(s['senior']) for s in staff]
    hist = [s['history'] for s in staff]
    leave = [set(s['leave']) for s in staff]
    offreq = [{H + d for d in s['off_requests'] if 0 <= d < D} for s in staff]
    avoid = [6 if s['avoid_nights'] else 0 for s in staff]
    weekends = [(H + d, H + d + 1) for d in range(5, D - 1, 7)]
    free_days = [[d for d in range(D) if d not in leave[p]] for p in range(P)]
    rng = random.Random(seed)
    rand, randrange = rng.random, rng.randrange

    mins = [s['min_shifts'] for s in staff]
    maxs = [s['max_shifts'] for s in staff]
    memo = [{} for _ in range(P)]

    def person_cost(p, s):
        """(hard violations, soft cost) of one full row s = history + roster (cached)."""
        v = memo[p].get(s)
        if v is None:
            n = D - s.count('-', H)
            hard = max(0, mins[p] - n, n - maxs[p])
            for r, i in HARD_RES:
                hard += len(r.findall(s, i))
            soft = 4 * len(RE_ISO.findall(s, 6)) + avoid[p] * s.count('N', H)
            for i in offreq[p]:
                if s[i] != '-':
                    soft += 10
            wk = 0
            for a, b in weekends:
                if s[a] != '-' or s[b] != '-':
                    wk += 1
            if len(memo[p]) > 100000:
                memo[p].clear()
            v = memo[p][s] = (hard, soft + 15 * max(0, wk - 2))
        return v

    def put(p, ns, lo=0, hi=D):
        """Write row ns for person p (it differs only on days lo..hi-1); return the change
        in coverage shortfall."""
        s, dc = lines[p], 0
        for d in range(lo, hi):
            a, b = s[H + d], ns[H + d]
            if a == b:
                continue
            if a != '-':
                k = IDX[a]
                cnt[d][k] -= 1
                dc += cnt[d][k] < dem[d][k]
                if senior[p]:
                    scnt[d][k] -= 1
                    dc += scnt[d][k] < sdem[d][k]
            if b != '-':
                k = IDX[b]
                dc -= cnt[d][k] < dem[d][k]
                cnt[d][k] += 1
                if senior[p]:
                    dc -= scnt[d][k] < sdem[d][k]
                    scnt[d][k] += 1
        lines[p] = ns
        return dc

    def move(rows, accept):
        """Apply rows [(p, new row, lo, hi)]; keep them if accept(delta) else undo."""
        old = [(p, lines[p], pc[p], lo, hi) for p, _, lo, hi in rows]
        dh = dc = ds = 0
        for p, ns, lo, hi in rows:
            h, so = person_cost(p, ns)
            dh, ds = dh + h - pc[p][0], ds + so - pc[p][1]
            pc[p] = (h, so)
            dc += put(p, ns, lo, hi)
        if accept(W * (dh + dc) + ds):
            cur[0] += dh + dc
            cur[1] += ds
            return True
        for p, s, c, lo, hi in old:
            put(p, s, lo, hi)
            pc[p] = c
        return False

    def respond(p, w, price=None):
        """Exact best row for p given the others: soft cost - w per shortfall it fills
        (- the coverage prices, if given)."""
        cost = []
        for d in range(D):
            if d in leave[p]:
                cost.append((0, INF, INF, INF))
                continue
            mine, row = lines[p][H + d], [0]
            for k in range(3):
                o = cnt[d][k] - (mine == SHIFTS[k])
                so = scnt[d][k] - (mine == SHIFTS[k])
                g = o < dem[d][k]
                if senior[p]:
                    g += so < sdem[d][k]
                b = 0.0
                if price:  # price, plus a nudge of 4 toward shifts short right now
                    b = price[0][d][k] + 4 * ((o < dem[d][k]) - (o > dem[d][k]))
                    if senior[p]:
                        b += price[1][d][k] + 4 * (so < sdem[d][k])
                row.append(10 * (H + d in offreq[p]) + avoid[p] * (k == 2) - w * g - b)
            cost.append(row)
        r = best_row(hist[p], cost, mins[p], maxs[p])
        return None if r is None else hist[p] + r

    def load(rows):
        """Make rows the current roster and recount everything."""
        nonlocal lines, cnt, scnt, pc
        lines = list(rows)
        cnt = [[0, 0, 0] for _ in range(D)]
        scnt = [[0, 0, 0] for _ in range(D)]
        for p in range(P):
            for d in range(D):
                c = lines[p][H + d]
                if c != '-':
                    cnt[d][IDX[c]] += 1
                    scnt[d][IDX[c]] += senior[p]
        pc = [person_cost(p, s) for p, s in enumerate(lines)]
        short = sum(max(0, dem[d][k] - cnt[d][k]) + max(0, sdem[d][k] - scnt[d][k])
                    for d in range(D) for k in range(3))
        cur[:] = [sum(h for h, _ in pc) + short, sum(s for _, s in pc)]

    def on_leave(p, seg, d1):
        """True if giving person p the shifts seg from day d1 on puts a shift on leave."""
        for j, c in enumerate(seg):
            if c != '-' and d1 + j in leave[p]:
                return True
        return False

    def improve_one(p, w, accept, price=None):
        """Move p to their best row (see respond) if accept(delta) allows it."""
        ns = respond(p, w, price)
        return ns is not None and ns != lines[p] and move([(p, ns, 0, D)], accept)

    def start():
        """Start roster: everyone in random order takes their best row given the others."""
        nonlocal W
        W = 30.0  # penalty weight of one hard violation or shortfall
        load([h + '-' * D for h in hist])
        for p in rng.sample(range(P), P):
            improve_one(p, 100.0, lambda dl: True)

    lines = cnt = scnt = pc = None
    cur = [0, 0]  # (hard violations + coverage shortfall, soft cost)

    def price_phase(until):
        """Coverage prices rise where a shift is short and fall where it is over-covered;
        each round everyone in random order takes their best row at the current prices.
        Returns the best feasible roster seen (or None)."""
        price = [[[15.0] * 3 for _ in range(D)] for _ in range(2)]
        found, found_cost, rnd = None, None, 0
        while time.time() - t0 < until:
            rnd += 1
            step = max(0.2, 0.8 * (1 - (rnd % 150) / 150))  # 0.8 -> 0.2, again every 150 rounds
            for d in range(D):
                for k in range(3):
                    price[0][d][k] = max(0.0, price[0][d][k] + step * (dem[d][k] - cnt[d][k]))
                    price[1][d][k] = max(0.0, price[1][d][k] + step * (sdem[d][k] - scnt[d][k]))
            for p in rng.sample(range(P), P):
                improve_one(p, 0.0, lambda dl: True, price)
            if cur[0] == 0 and (found is None or cur[1] < found_cost):
                found, found_cost = list(lines), cur[1]
                if cur[1] <= target:
                    break
        return found

    start()
    T0, T1 = 4.0, 0.3
    found = price_phase(PRICE * time_cap)
    if found is not None:
        load(found)
        T0 = T0_WARM
    best, best_key = list(lines), tuple(cur)
    run0 = time.time() - t0  # start time of the current run
    restart_at = run0 + RESTART  # next restart check

    end = time_cap - POLISH  # annealing stops here
    temp, it = T0, 0
    sa = lambda dl: dl <= 0 or rand() < math.exp(-dl / temp)
    while True:
        it += 1
        if it % 1024 == 0:
            el = time.time() - t0
            if el > end or (best_key[0] == 0 and best_key[1] <= target):
                break
            if best_key[0] and el > restart_at:  # no feasible roster yet: start again
                start()
                run0, restart_at = el, el + RESTART
            temp = T0 * (T1 / T0) ** ((el - run0) / (end - run0))
            W = min(W * 1.01, 1000.0) if cur[0] else max(W * 0.999, 20.0)
        r = rand()
        if it % 4096 == 0 and temp < 1.0:
            ok = improve_one(randrange(P), W, lambda dl: True)
        elif r < 0.45:  # change one cell
            p = randrange(P)
            d = free_days[p][randrange(len(free_days[p]))]
            s, new = lines[p], '-ELN'[randrange(4)]
            ok = new != s[H + d] and move([(p, s[:H + d] + new + s[H + d + 1:], d, d + 1)], sa)
        else:  # swap days d1..d2-1 between two people
            p1, p2 = randrange(P), randrange(P)
            L = 1 if r < 0.75 else 2 + randrange(6)
            d1 = randrange(D - L + 1)
            d2 = d1 + L
            s1, s2 = lines[p1], lines[p2]
            g1, g2 = s1[H + d1:H + d2], s2[H + d1:H + d2]
            ok = False
            if p1 != p2 and g1 != g2 and not on_leave(p1, g2, d1) and not on_leave(p2, g1, d1):
                ok = move([(p1, s1[:H + d1] + g2 + s1[H + d2:], d1, d2),
                           (p2, s2[:H + d1] + g1 + s2[H + d2:], d1, d2)], sa)
        if ok and tuple(cur) < best_key:
            best, best_key = list(lines), tuple(cur)

    # polish: best rows one person at a time, while that lowers (violations, cost)
    load(best)
    W, improved = 1000.0, True
    while improved and time.time() - t0 < time_cap:
        improved = False
        for p in rng.sample(range(P), P):
            if time.time() - t0 < time_cap:
                improved |= improve_one(p, W, lambda dl: dl < 0)
    return {staff[p]['id']: lines[p][H:] for p in range(P)}


def main():
    inst = json.load(open(sys.argv[1]))
    with open(sys.argv[2], 'w') as f:
        json.dump(solve(inst, inst['target_cost']), f)


if __name__ == '__main__':
    main()
PYEOF
