"""Ward roster search using bit-mask scoring and pairwise dynamic programming."""

import json
import math
import random
import sys
import time

ALPHABET = '-ELN'
DAYS = 28
ROSTER = ((1 << DAYS) - 1) << 7
ISO = ROSTER ^ (1 << 34)
SAT = sum(1 << (d + 7) for d in (5, 12, 19, 26))
BITS = [1 << (d+7) for d in range(DAYS)]


def masks(s):
    return [sum(1 << d for d, t in enumerate(s) if t == c) for c in 'ELN']


# State: last shift, run lengths for work and nights, and whether an
# off day follows a night (which requires one more off day).
STATES = [(0,0,0,False), (0,0,0,True)]
STATES += [(s,w,0,False) for s in (1,2) for w in range(1,6)]
STATES += [(3,w,n,False) for w in range(1,6) for n in range(1,min(w,3)+1)]
TRANS = []
for s,w,n,c in STATES:
    ts = [STATES.index((0,0,0,s==3))]
    for t in (1,2,3):
        state = (t,w+1,(n+1) if t==3 else 0,False)
        ts.append(-1 if c or (s==2 and t==1) or (s==3 and t!=3) or state not in STATES else STATES.index(state))
    TRANS.append(ts)
WORK_ST = [int(s!=0) for s,w,n,c in STATES]
ISO_ST = [int(w==1) for s,w,n,c in STATES]


def history_state(h):
    s = ALPHABET.index(h[-1])
    if s == 0:
        return int(h[-2]=='N')
    w = len(h) - len(h.rstrip('ELN'))
    n = len(h) - len(h.rstrip('N'))
    return STATES.index((s,min(w,5),min(n,3),False))


# For each possible pair of assignments and current automata, cache the
# next automata and isolated-day cost. Invalid moves carry a negative key.
PSTEPS = [[(-1, 0, 0)]*1024 for _ in range(16)]
for a in range(4):
    for b in range(4):
        tt = PSTEPS[(a<<2)|b]
        for p in range(len(STATES)):
            u = TRANS[p][a]
            if u < 0:
                continue
            for q in range(len(STATES)):
                v = TRANS[q][b]
                if v < 0:
                    continue
                tt[p|(q<<5)] = (u|(v<<5), 4*((not a and ISO_ST[p])+(not b and ISO_ST[q])), (1 if a or WORK_ST[p] else 0) + (2 if b or WORK_ST[q] else 0))

WSTEP = []
for action in range(4):
    arr = [(0,0)]*16
    for old in range(16):
        w1,w2=old&3,old>>2
        a,b = bool(action&1),bool(action&2)
        arr[old] = ((min(w1+a,2)|(min(w2+b,2)<<2))<<10,15*((a and w1==2)+(b and w2==2)))
    WSTEP.append(arr)


def pair_opt(days, si, sj):
    # Two automata, two weekend counters, and one total shift counter.
    # Work count of the other row follows from preserving total coverage.
    dp = {si | (sj << 5): 0}
    for d, (options, lower, upper, bound) in enumerate(days):
        nextdp = {}
        for a,b,mask,delta in options:
            table = PSTEPS[(a<<2)|b]
            work = (a != 0)<<14
            add = (delta<<28)+mask
            ll,uu=(lower<<14)-work,(upper<<14)+16383-work
            if d%7==6:
                for key, value in dp.items():
                    if key<ll or key>uu:
                        continue
                    nxt,isol,wk = table[key&1023]
                    if nxt<0:
                        continue
                    wg, penalty = WSTEP[wk][(key>>10)&15]
                    nk = ((key&~16383)+work)|wg|nxt
                    nv = value+add+((isol+penalty)<<28)
                    if nv < nextdp.get(nk, bound):
                        nextdp[nk]=nv
            else:
                for key, value in dp.items():
                    if key<ll or key>uu:
                        continue
                    nxt,isol,wk = table[key&1023]
                    if nxt<0:
                        continue
                    nk = ((key&~1023)+work)|nxt
                    nv = value+add+((isol<<28) if d else 0)
                    if nv < nextdp.get(nk,bound):
                        nextdp[nk]=nv
        if not nextdp:
            return None
        dp = nextdp
    return min(dp.values())


def solve(data, save, deadline, seed=103, trace=False, incumbent=None):
    people = data['staff']
    size = len(people)
    rng = random.Random(seed)
    rand = rng.random
    def ri(n,stop=None):
        if stop is None:
            return int(rand()*n)
        return n+int(rand()*(stop-n))
    def choice(sequence):
        return sequence[int(rand()*len(sequence))]
    sen = [int(p['senior']) for p in people]
    group = [[i for i in range(size) if sen[i] == k] for k in range(2)]
    same = [group[sen[i]] for i in range(size)]
    lo = [p['min_shifts'] for p in people]
    hi = [p['max_shifts'] for p in people]
    avoid = [6 * p['avoid_nights'] for p in people]
    leave = [sum(BITS[d] for d in set(p['leave'])) for p in people]
    request = [sum(BITS[d] for d in set(p['off_requests'])) for p in people]
    dem = [[0]+[x[c] for c in 'ELN'] for x in data['demand']]
    sdem = [[0]+[x[c] for c in 'ELN'] for x in data['senior_demand']]
    hist = [masks(p['history']) for p in people]
    hstate = [history_state(p['history']) for p in people]

    def score(i, e, l, n):
        # Bit 0 is day -7; the high 28 bits are the editable roster.
        # Each invalid sequence is detected at its right endpoint.
        w = e | l | n
        nw = (w & ROSTER).bit_count()
        w2 = w & (w << 1)
        n2 = n & (n << 1)
        # In addition to L->E, a night must be followed by another
        # night or by two off days (restricted to the planning horizon).
        rest = ((l << 1) & e) | ((n << 1) & (e | l)) | ((n << 2) & ~(n << 1) & w)
        v = ((rest | (w2 & (w2 << 2) & (w2 << 4)) | (n2 & (n2 << 2))) & ROSTER).bit_count()
        k = lo[i]-nw if nw < lo[i] else nw-hi[i] if nw > hi[i] else 0
        wk = ((w | (w >> 1)) & SAT).bit_count()
        cost = (w & request[i]).bit_count() * 10
        if avoid[i]:
            cost += (n & ROSTER).bit_count() * 6
        cost += (wk-2)*15 if wk > 2 else 0
        cost += (w & ~((w << 1) | (w >> 1)) & ISO).bit_count()*4
        return v, k, cost

    def output(rows):
        sol = {}
        for p, (e,l,n) in zip(people, rows):
            sol[p['id']] = ''.join('E' if e&b else 'L' if l&b else 'N' if n&b else '-' for b in BITS)
        save(sol)

    # Assign the required coverage without trying to sequence shifts yet.
    rows = [r[:] for r in hist]
    shift = [[0]*size for _ in BITS]
    cnt = [[0]*4 for _ in BITS]
    scnt = [[0]*4 for _ in BITS]
    for d,b in enumerate(BITS):
        avail = [i for i in range(size) if not leave[i]&b]
        rng.shuffle(avail)
        for senior_only in (True, False):
            for s in (3, 1, 2):
                num = (sdem[d][s]-scnt[d][s]) if senior_only else (dem[d][s]-cnt[d][s])
                for _ in range(num):
                    eligible = [i for i in avail if not senior_only or sen[i]]
                    if not eligible:
                        break
                    i = eligible[0]
                    avail.remove(i)
                    shift[d][i] = s
                    cnt[d][s] += 1
                    scnt[d][s] += sen[i]
                    rows[i][s-1] |= b
    old = [score(i,*r) for i,r in enumerate(rows)]
    vtot, ktot, cost = map(sum,zip(*old))
    htot = sum(max(0,dem[d][s]-cnt[d][s])+max(0,sdem[d][s]-scnt[d][s]) for d in range(DAYS) for s in (1,2,3))
    def recombine(i,j,allowance):
        opts = []
        possible = forced = 0
        limit = (old[i][2]+old[j][2]+allowance+1)<<28
        total = sum((r[i]!=0)+(r[j]!=0) for r in shift)
        lower = max(lo[i],total-hi[j]); upper = min(hi[i],total-lo[j])
        for d,b in enumerate(BITS):
            a,t = shift[d][i],shift[d][j]
            ci,cj = 10*bool(request[i]&b),10*bool(request[j]&b)
            o = [(a,t,0,ci*(a!=0)+cj*(t!=0)+avoid[i]*(a==3)+avoid[j]*(t==3))]
            if a != t and not ((t and leave[i]&b) or (a and leave[j]&b)):
                outgoing = a if sen[i] else t
                if sen[i]==sen[j] or not outgoing or scnt[d][outgoing] > sdem[d][outgoing]:
                    o.append((t,a,1<<d,ci*(t!=0)+cj*(a!=0)+avoid[i]*(t==3)+avoid[j]*(a==3)))
            opts.append(o)
        days = [None]*28
        for d in range(27,-1,-1):
            o = opts[d]
            days[d] = (o,lower-possible,upper-forced,limit)
            limit -= min(opt[3] for opt in o)<<28
            possible += any(a for a,t,x,c in o)
            forced += all(a for a,t,x,c in o)
        value = pair_opt(days, hstate[i], hstate[j])
        if value is None or value >> 28 > old[i][2]+old[j][2]+allowance:
            return 0
        pattern = value & ((1<<28)-1)
        if not pattern:
            return 0
        e,l,n = rows[i]; f,g,k = rows[j]
        bm = pattern<<7
        x,y,z = (e^f)&bm,(l^g)&bm,(n^k)&bm
        rows[i], rows[j] = (e^x,l^y,n^z),(f^x,g^y,k^z)
        sign = sen[i]-sen[j]
        while pattern:
            bit = pattern & -pattern
            d = bit.bit_length()-1
            pattern ^= bit
            r = shift[d]; a,t = r[i],r[j]; r[i],r[j] = t,a
            if sign:
                if a: scnt[d][a] -= sign
                if t: scnt[d][t] += sign
        delta = -(old[i][2]+old[j][2])
        old[i],old[j] = score(i,*rows[i]),score(j,*rows[j])
        return delta+old[i][2]+old[j][2]

    best = 10**9
    start = time.monotonic()
    epoch = 0
    record = None
    if incumbent is not None:
        for d,b in enumerate(BITS):
            cnt[d] = [0]*4
            scnt[d] = [0]*4
        rows = [r[:] for r in hist]
        for i,p in enumerate(people):
            r=incumbent[p['id']]
            for d,c in enumerate(r):
                a=ALPHABET.index(c)
                shift[d][i]=a
                if a:
                    cnt[d][a]+=1
                    scnt[d][a]+=sen[i]
                    rows[i][a-1] |= BITS[d]
        old=[score(i,*r) for i,r in enumerate(rows)]
        vtot,ktot,cost=map(sum,zip(*old))
        htot=0
        best=cost
        record=rows[:],[r[:] for r in shift],[r[:] for r in cnt],[r[:] for r in scnt],old[:]
        epoch=35*(1+seed%5)
    if not (vtot or ktot or htot):
        best = cost
        record = rows[:], [r[:] for r in shift], [r[:] for r in cnt], [r[:] for r in scnt], old[:]
        output(rows)
        if best <= data['target_cost']:
            return True
    while time.monotonic() < deadline:
        # Cooling and reheating give the search repeated opportunities to escape.
        phase = epoch % 35
        if epoch >= 35 and not phase and record is not None:
            rows, shift, cnt, scnt, old = record[0][:], [r[:] for r in record[1]], [r[:] for r in record[2]], [r[:] for r in record[3]], record[4][:]
            cost = best
            vtot = ktot = htot = 0
        cycle = epoch // 35
        temp = (9 if cycle == 0 else (2.4,3.7,1.7,2.8,4.8)[cycle%5]) * (0.89 ** phase) + 0.6
        wv, wk, wh = (27,22,33) if not cycle else ((14,14,21),(19,16,23),(23,19,26),(16,13,23),(32,22,36))[cycle%5]
        if phase >= 23:
            wv += 6
            wk += 6
            wh += 7
        accept = [math.exp(-delta/temp) for delta in range(250)]
        for it in range(10000):
            d = int(rand()*28)
            i = int(rand()*size)
            ds = shift[d]
            a = ds[i]
            b = BITS[d]
            move = rand()
            e,l,n = rows[i]
            hv = 0
            if move < 0.17:
                # Insert, delete, or change one shift.
                t = int(rand()*4)
                if t == a or (t and leave[i]&b):
                    continue
                cd, sd = cnt[d], scnt[d]
                di, si = dem[d], sdem[d]
                senior = sen[i]
                if a:
                    hv += (cd[a] <= di[a]) + (senior and sd[a] <= si[a])
                if t:
                    hv -= (cd[t] < di[t]) + (senior and sd[t] < si[t])
                ee = e ^ (b if (a==1 or t==1) else 0)
                ll = l ^ (b if (a==2 or t==2) else 0)
                nn = n ^ (b if (a==3 or t==3) else 0)
                vi,ki,ci = score(i,ee,ll,nn)
                oi,pi,xi = old[i]
                dv,dk,dc = vi-oi,ki-pi,ci-xi
                diff = wh*hv + wv*dv + wk*dk + dc
                if diff > 0 and (diff >= len(accept) or rand() >= accept[diff]):
                    continue
                ds[i] = t
                if a:
                    cd[a] -= 1
                    sd[a] -= senior
                if t:
                    cd[t] += 1
                    sd[t] += senior
                rows[i] = (ee,ll,nn)
                old[i] = (vi,ki,ci)
            else:
                # Exchange the assignments of two people on one or more days.
                j = choice(same[i]) if rand()<0.57 else int(rand()*size)
                if i == j:
                    continue
                t = ds[j]
                if move < 0.86:
                    if t == a or (t and leave[i]&b) or (a and leave[j]&b):
                        continue
                    x = b if (a==1 or t==1) else 0
                    y = b if (a==2 or t==2) else 0
                    z = b if (a==3 or t==3) else 0
                    changes = ((d,a,t),)
                    if sen[i] != sen[j]:
                        outgoing, incoming = (a,t) if sen[i] else (t,a)
                        sd, si = scnt[d], sdem[d]
                        hv = int(outgoing != 0 and sd[outgoing] <= si[outgoing]) - int(incoming != 0 and sd[incoming] < si[incoming])
                else:
                    length = ri(2,9)
                    if d+length > 28:
                        continue
                    f,g,k = rows[j]
                    mask = ((1 << length)-1) << (d+7)
                    if ((f|g|k)&leave[i] | (e|l|n)&leave[j]) & mask:
                        continue
                    x,y,z = (e^f)&mask,(l^g)&mask,(n^k)&mask
                    if not (x|y|z):
                        continue
                    changes = None
                    if sen[i] != sen[j]:
                        changes = [(day,shift[day][i],shift[day][j]) for day in range(d,d+length) if shift[day][i] != shift[day][j]]
                        for day,u,v in changes:
                            outgoing, incoming = (u,v) if sen[i] else (v,u)
                            sd, si = scnt[day], sdem[day]
                            hv += int(outgoing != 0 and sd[outgoing] <= si[outgoing]) - int(incoming != 0 and sd[incoming] < si[incoming])
                f,g,k = rows[j]
                ee,ll,nn = e^x,l^y,n^z
                ff,gg,kk = f^x,g^y,k^z
                vi,ki,ci = score(i,ee,ll,nn)
                vj,kj,cj = score(j,ff,gg,kk)
                oi,pi,xi = old[i]
                oj,pj,xj = old[j]
                dv,dk,dc = vi+vj-oi-oj,ki+kj-pi-pj,ci+cj-xi-xj
                diff = wh*hv + wv*dv + wk*dk + dc
                if diff > 0 and (diff >= len(accept) or rand() >= accept[diff]):
                    continue
                if changes is None:
                    for day in range(d,d+length):
                        r = shift[day]; r[i],r[j] = r[j],r[i]
                else:
                    sign = sen[i]-sen[j]
                    for day,u,v in changes:
                        r = shift[day]; r[i],r[j] = v,u
                        if sign:
                            if u: scnt[day][u] -= sign
                            if v: scnt[day][v] += sign
                rows[i], rows[j] = (ee,ll,nn), (ff,gg,kk)
                old[i],old[j] = (vi,ki,ci),(vj,kj,cj)
            vtot += dv
            ktot += dk
            cost += dc
            htot += hv
            if not (vtot or ktot or htot) and cost < best:
                best = cost
                record = rows[:], [r[:] for r in shift], [r[:] for r in cnt], [r[:] for r in scnt], old[:]
                output(rows)
                if trace: print('best',best,'time',round(time.monotonic()-start,3), 'epoch',epoch, file=sys.stderr)
                if best <= data['target_cost']:
                    return True
        if not (vtot or ktot or htot) and epoch >= 13:
            expensive=[i for i in range(size) if old[i][2]]
            for attempt in range(32):
                if attempt % 4 == 0 and time.monotonic() >= deadline:
                    break
                i = choice(expensive) if expensive and attempt%4 else ri(size)
                j = ri(size)
                if i==j:
                    continue
                if not (old[i][2]+old[j][2]) and attempt%4:
                    continue
                cost += recombine(i,j,0)
            if cost < best:
                best = cost
                record = rows[:], [r[:] for r in shift], [r[:] for r in cnt], [r[:] for r in scnt], old[:]
                output(rows)
                if trace: print('DP best',best,'time',round(time.monotonic()-start,3), 'epoch',epoch, file=sys.stderr)
                if best <= data['target_cost']:
                    return True
        if trace and epoch % 15 == 14: print(epoch,round(time.monotonic()-start,2),vtot,ktot,htot,cost,file=sys.stderr)
        epoch += 1
    return False


def main():
    start = time.monotonic()
    with open(sys.argv[1]) as f:
        data = json.load(f)
    incumbent = None
    best = float('inf')
    def save(sol):
        nonlocal incumbent, best
        # The search reports progressively better feasible rosters. Across
        # independent starts, keep the best of all the starts.
        cost = 0
        for p in data['staff']:
            row = sol[p['id']]
            padded = p['history'][-1] + row
            cost += 10*sum(row[d]!='-' for d in set(p['off_requests']))
            cost += 6*p['avoid_nights']*row.count('N')
            cost += 15*max(0,sum(row[d:d+2]!='--' for d in (5,12,19,26))-2)
            cost += 4*sum(padded[d]=='-' and padded[d+1]!='-' and padded[d+2]=='-' for d in range(27))
        if cost<best:
            best=cost
            incumbent=sol
            with open(sys.argv[2], 'w') as f:
                json.dump(sol, f)
    deadline = start + 58.5
    for seed, seconds, resume in ((103,7,False),(101,8,False),(104,7,True),(106,8,False),(107,8,True),(111,7,False),(113,13,True)):
        subdeadline = min(time.monotonic()+seconds, deadline)
        if solve(data, save, subdeadline, seed, incumbent=incumbent if resume else None):
            return
        if time.monotonic() >= deadline:
            break


if __name__ == '__main__':
    main()
