"""Development-only solver for rednote-trip-planner.

Enumerates feasible day plans from a ground truth, then 3-day itineraries within budget.
Used to prove the task is solvable, to calibrate the budget, to write the oracle, and
(via dev/analyze_traps.py) to measure how much each labelled update matters.

    python3 tasks/rednote-trip-planner/dev/solve.py [--budget N] [--write-oracle]
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK / "tests"))
from check_itinerary import check, minutes  # noqa: E402

MAX_SIGHTS_PER_DAY = 3


def fmt(m):
    return f"{m // 60:02d}:{m % 60:02d}"


def day_plans(truth, date):
    """All feasible single-day plans as lists of (place_id, category, arrive, leave),
    scheduling each stop as early as possible for a given order."""
    req, places, travel = truth["request"], truth["places"], truth["travel_min"]
    wd = dt.date.fromisoformat(date).weekday()
    ok = {pid: p for pid, p in places.items()
          if p["city"] == req["city"] and not p["closed_permanently"] and p["hours"][str(wd)]
          and (p["category"] == "attraction" or wd in p["non_spicy_days"])}
    sights = [p for p in ok if ok[p]["category"] == "attraction"]
    meals = [p for p in ok if ok[p]["category"] == "restaurant"]
    windows = [tuple(map(minutes, req["lunch_start"])), tuple(map(minutes, req["dinner_start"]))]
    end = minutes(req["day_end"])
    out = []

    step = req.get("slot_minutes", 1)
    full_all = truth.get("full_slots", {})

    def place_stop(pid, ready, window=None):
        """Earliest bookable arrive time (on the slot grid, not full) that fits the stop."""
        dur = req["meal_min"] if window else ok[pid]["visit_min"]
        full = {minutes(t) for t in full_all.get(f"{pid}|{date}", [])}
        for o, c in ok[pid]["hours"][str(wd)]:
            a = max(ready, minutes(o), window[0] if window else 0)
            a = -(-a // step) * step
            while a + dur <= minutes(c) and not (window and a > window[1]):
                if a not in full:
                    return a, a + dur
                a += step
        return None

    def dfs(stops, last, t, n_meals, n_sights):
        if n_meals == 2 and n_sights >= req["min_attractions_per_day"]:
            out.append(list(stops))
        used = {s[0] for s in stops}
        cands = [(m, windows[n_meals]) for m in meals if m not in used] if n_meals < 2 else []
        if n_sights < MAX_SIGHTS_PER_DAY:
            cands += [(s, None) for s in sights if s not in used]
        for pid, win in cands:
            r = place_stop(pid, t + travel[last][pid], win)
            if r and r[1] <= end:
                stops.append((pid, ok[pid]["category"], *r))
                dfs(stops, pid, r[1], n_meals + (win is not None), n_sights + (win is None))
                stops.pop()

    dfs([], "hotel", minutes(req["day_start"]), 0, 0)
    return out


def itineraries(truth, budget=None, limit=None):
    """Yield (cost, [day1_plan, day2_plan, day3_plan]) within budget, cheapest day sets first."""
    req, places = truth["request"], truth["places"]
    budget = req["budget"] if budget is None else budget
    bit = {pid: 1 << i for i, pid in enumerate(places)}
    days = []
    for date in req["dates"]:
        best = {}
        for plan in day_plans(truth, date):
            key = frozenset(s[0] for s in plan)
            best.setdefault(key, plan)
        days.append(sorted(((sum(places[p]["price"] for p in k), sum(bit[p] for p in k), pl)
                            for k, pl in best.items()), key=lambda t: t[0]))
    if not all(days):
        return
    must = sum(bit[p] for p in req["must_visit"])
    min2, min3 = days[1][0][0], days[2][0][0]
    n = 0
    for c1, m1, p1 in days[0]:
        if c1 + min2 + min3 > budget:
            return
        for c2, m2, p2 in days[1]:
            if c1 + c2 + min3 > budget:
                break
            if m1 & m2:
                continue
            for c3, m3, p3 in days[2]:
                if c1 + c2 + c3 > budget:
                    break
                if m3 & (m1 | m2) or (m1 | m2 | m3) & must != must:
                    continue
                yield c1 + c2 + c3, [p1, p2, p3]
                n += 1
                if limit and n >= limit:
                    return


def to_json(truth, plans):
    first_note = {}
    for nid, pid in sorted(truth["notes"].items()):
        first_note.setdefault(pid, nid)
    return {"days": [{"date": d, "stops": [
        {"note_id": first_note[pid], "type": cat, "arrive": fmt(a), "leave": fmt(b)} for pid, cat, a, b in plan]}
        for d, plan in zip(truth["request"]["dates"], plans)]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write-oracle", action="store_true")
    ap.add_argument("--budget", type=int, default=None)
    ap.add_argument("--limit", type=int, default=200000)
    args = ap.parse_args()
    truth = json.loads((TASK / "tests" / "ground_truth.json").read_text())
    places = truth["places"]
    budget = args.budget or truth["request"]["budget"]

    found = list(itineraries(truth, budget, args.limit))
    print(f"budget {budget}: {len(found)}{'+' if len(found) >= args.limit else ''} valid itineraries")
    if not found:
        print("NO SOLUTION")
        return
    cost, plans = min(found, key=lambda t: t[0])
    print(f"cheapest: {cost} CNY")
    itinerary = to_json(truth, plans)
    assert not check(itinerary, truth), check(itinerary, truth)
    for d, plan in zip(truth["request"]["dates"], plans):
        print(d, [(places[p]["name"], fmt(a), fmt(b)) for p, _, a, b in plan])
    if args.write_oracle:
        text = json.dumps(itinerary, indent=2)
        (TASK / "dev" / "oracle_itinerary.json").write_text(text + "\n")
        books = "\n".join(f"rednote book {s['note_id']} --date {d['date']} --time {s['arrive']}"
                          for d in itinerary["days"] for s in d["stops"])
        (TASK / "solution" / "solve.sh").write_text(
            "#!/bin/bash\n# Oracle: book every stop of a known-valid itinerary (found by dev/solve.py from the\n"
            "# ground truth and the booking availability), then write the itinerary.\n"
            "set -euo pipefail\n\n" + books + "\n\ncat > /app/itinerary.json <<'JSON'\n" + text + "\nJSON\n"
            "\nrednote bookings\n")
        print("wrote dev/oracle_itinerary.json and solution/solve.sh")

if __name__ == "__main__":
    main()
