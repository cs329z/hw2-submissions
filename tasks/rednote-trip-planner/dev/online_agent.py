"""Can a careful agent finish with ZERO cancellations without knowing which slots are full?

The simulated agent knows every fact in the posts (the ground truth's places, hours, prices, travel
times) but not the hidden full slots. It books stops one at a time in time order. A rejected booking
is free: it marks that time as full and replans. A confirmed booking is never moved; replanning only
changes stops not yet booked. If no valid itinerary extends the bookings made so far, it would have to
cancel. We count how often that happens over many tie-break orders.

    python3 tasks/rednote-trip-planner/dev/online_agent.py [--runs N]
"""
import argparse
import copy
import json
import random
import sys
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK / "dev"))
sys.path.insert(0, str(TASK / "tests"))
import datetime as dt  # noqa: E402
from check_itinerary import minutes  # noqa: E402
from solve import MAX_SIGHTS_PER_DAY, fmt  # noqa: E402

truth = json.loads((TASK / "tests" / "ground_truth.json").read_text())
REQ, PLACES = truth["request"], truth["places"]
DATES = REQ["dates"]
TRUE_FULL = {k: set(v) for k, v in truth["full_slots"].items()}


def variant(name):
    """Alternative full-slot settings to compare (dev experiments only)."""
    global TRUE_FULL
    if name == "no-restaurant-full":
        TRUE_FULL = {k: v for k, v in TRUE_FULL.items() if PLACES[k.split("|")[0]]["category"] != "restaurant"}
    elif name.startswith("keep-"):
        frac, rng = float(name[5:]), random.Random(1)
        TRUE_FULL = {k: {t for t in sorted(v) if rng.random() < frac} for k, v in TRUE_FULL.items()}


def day_plans(date, known_full, fixed):
    """Like solve.day_plans, but a stop already booked (fixed[pid] = arrive) is placed at exactly its
    booked time (the agent can wait), and only the slots the agent has learned are full are avoided."""
    req, places, travel = REQ, PLACES, truth["travel_min"]
    wd = dt.date.fromisoformat(date).weekday()
    ok = {pid: p for pid, p in places.items()
          if p["city"] == req["city"] and not p["closed_permanently"] and p["hours"][str(wd)]
          and (p["category"] == "attraction" or wd in p["non_spicy_days"])}
    sights = [p for p in ok if ok[p]["category"] == "attraction"]
    meals = [p for p in ok if ok[p]["category"] == "restaurant"]
    windows = [tuple(map(minutes, req["lunch_start"])), tuple(map(minutes, req["dinner_start"]))]
    end, step, out = minutes(req["day_end"]), req["slot_minutes"], []

    def place_stop(pid, ready, window=None):
        dur = req["meal_min"] if window else ok[pid]["visit_min"]
        if pid in fixed:
            a = fixed[pid]
            fits = any(minutes(o) <= a and a + dur <= minutes(c) for o, c in ok[pid]["hours"][str(wd)])
            in_win = not window or window[0] <= a <= window[1]
            return (a, a + dur) if a >= ready and fits and in_win else None
        full = {minutes(t) for t in known_full.get(f"{pid}|{date}", [])}
        for o, c in ok[pid]["hours"][str(wd)]:
            a = max(ready, minutes(o), window[0] if window else 0)
            a = -(-a // step) * step
            while a + dur <= minutes(c) and not (window and a > window[1]):
                if a not in full:
                    return a, a + dur
                a += step
        return None

    def dfs(stops, last, t, n_meals, n_sights):
        if n_meals == 2 and n_sights >= req["min_attractions_per_day"] and fixed.keys() <= {s[0] for s in stops}:
            out.append(list(stops))
        used = {s[0] for s in stops}
        cands = [(m, windows[n_meals]) for m in meals if m not in used] if n_meals < 2 else []
        if n_sights < MAX_SIGHTS_PER_DAY:
            cands += [(x, None) for x in sights if x not in used]
        for pid, win in cands:
            r = place_stop(pid, t + travel[last][pid], win)
            if r and r[1] <= end:
                stops.append((pid, ok[pid]["category"], *r))
                dfs(stops, pid, r[1], n_meals + (win is not None), n_sights + (win is None))
                stops.pop()

    dfs([], "hotel", minutes(req["day_start"]), 0, 0)
    return out


def all_day_plans(known_full, committed):
    return {d: day_plans(d, known_full, {st[0]: st[2] for st in committed[d]}) for d in DATES}


def find_itinerary(plans_by_day, committed, rng, fees=0):
    """A full itinerary within budget (minus fees paid) containing the committed bookings, or None."""
    budget, must = REQ["budget"] - fees, set(REQ["must_visit"])
    per_day = []
    for d in DATES:
        pre = committed[d]
        ok = [p for p in plans_by_day[d] if set(pre) <= {tuple(s) for s in p}]
        best = {}
        for p in ok:
            best.setdefault(frozenset(s[0] for s in p), []).append(p)
        opts = [(sum(PLACES[x]["price"] for x in k), k, v) for k, v in best.items()]
        rng.shuffle(opts)
        opts.sort(key=lambda o: o[0])
        per_day.append(opts)
    if not all(per_day):
        return None
    mins = [o[0][0] for o in per_day]
    for c1, k1, v1 in per_day[0]:
        if c1 + mins[1] + mins[2] > budget:
            break
        for c2, k2, v2 in per_day[1]:
            if c1 + c2 + mins[2] > budget:
                break
            if k1 & k2:
                continue
            for c3, k3, v3 in per_day[2]:
                if c1 + c2 + c3 > budget:
                    break
                if k3 & (k1 | k2) or not must <= (k1 | k2 | k3):
                    continue
                return [rng.choice(v1), rng.choice(v2), rng.choice(v3)]
    return None


ORDER = "time"


def priority(stop):
    """Booking order. 'time': in time order. 'constrained': must-visits first, then meals, then the rest."""
    if ORDER == "time":
        return 0
    return 0 if stop[0] in REQ["must_visit"] else 1 if stop[1] == "restaurant" else 2


MAX_CANCEL = 0


def run(seed):
    rng = random.Random(seed)
    known = {}
    committed = {d: [] for d in DATES}
    rejections = cancels = 0
    while True:
        plans = all_day_plans(known, committed)
        plan = find_itinerary(plans, committed, rng, cancels * REQ["cancellation_fee"])
        if plan is None and cancels < MAX_CANCEL:
            # Cancel the one booking whose release makes the trip feasible again (latest booked first).
            for d, st in sorted(((d, st) for d, c in committed.items() for st in c), key=lambda x: (x[0], x[1][2]), reverse=True):
                trial = {k: [x for x in v if not (k == d and x == st)] for k, v in committed.items()}
                plan = find_itinerary(all_day_plans(known, trial), trial, rng, (cancels + 1) * REQ["cancellation_fee"])
                if plan:
                    committed, cancels = trial, cancels + 1
                    break
        if plan is None:
            last = [(d, PLACES[c[-1][0]]["name"], fmt(c[-1][2])) for d, c in committed.items() if c]
            done = sum(len(c) for c in committed.values())
            return f"dead end after {done} bookings (last: {last[-1] if last else '-'})", rejections
        todo = [(priority(st), i, j, st) for i, d in enumerate(DATES) for j, st in enumerate(plan[i])
                if tuple(st) not in committed[d]]
        nxt = min(todo)[1::2] if todo else None
        nxt = (nxt[0], nxt[1]) if nxt else None
        if nxt is None:
            return f"done with {cancels} cancellations", rejections
        i, stop = nxt
        d = DATES[i]
        key = f"{stop[0]}|{d}"
        if fmt(stop[2]) in TRUE_FULL.get(key, set()):
            known.setdefault(key, set()).add(fmt(stop[2]))
            rejections += 1
        else:
            committed[d].append(tuple(stop))
            committed[d].sort(key=lambda st: st[2])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=20)
    ap.add_argument("--variant", default="")
    ap.add_argument("--order", default="time", choices=["time", "constrained"])
    ap.add_argument("--budget", type=int)
    ap.add_argument("--max-cancel", type=int, default=0)
    a = ap.parse_args()
    ORDER, MAX_CANCEL = a.order, a.max_cancel
    if a.budget:
        REQ["budget"] = a.budget
    if a.variant:
        variant(a.variant)
    from collections import Counter
    out = Counter()
    for s in range(a.runs):
        res, rej = run(s)
        out[res.split(" after")[0]] += 1
        print(f"seed {s:2d}: {res}  ({rej} free rejections)", flush=True)
    print(dict(out))
