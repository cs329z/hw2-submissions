"""Check that the verifier accepts valid itineraries and rejects incorrect or incomplete ones.

    python3 tasks/rednote-trip-planner/dev/test_verifier.py

Each case is written to dev/verifier_cases/<name>.json and judged by tests/check_itinerary.py
in a subprocess, exactly as the real verifier runs.
"""
import copy
import json
import subprocess
import sys
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TASK / "tests"))
sys.path.insert(0, str(TASK / "dev"))
import generate_data as G  # noqa: E402
from check_itinerary import check  # noqa: E402
from solve import itineraries, to_json  # noqa: E402

truth = json.loads((TASK / "tests" / "ground_truth.json").read_text())
oracle = json.loads((TASK / "dev" / "oracle_itinerary.json").read_text())
places, notes = truth["places"], truth["notes"]
CASES = TASK / "dev" / "verifier_cases"
CASES.mkdir(exist_ok=True)
for old in CASES.glob("*.json"):
    old.unlink()
NOTE_OF = {}
for nid, pid in sorted(notes.items()):
    NOTE_OF.setdefault(pid, []).append(nid)

# Which rule the verifier must flag when an agent misses each critical update.
TRAP_RULE = {"noodles_now_spicy": "7", "wonton_price": "9", "hotpot_closed": "5",
             "panda_monday_and_price": "5,9", "panda_winter_hours": "5", "teahouse_tuesday": "5",
             "night_market_days": "5", "grandma_monday": "5", "cafe_winter_hours": "5"}


def alternative():
    """A valid plan with a different set of attractions from the oracle (at a budget equal to the
    cheapest plan, the restaurant set is unique, but the attractions are not)."""
    oracle_sights = {notes[s["note_id"]] for d in oracle["days"] for s in d["stops"] if s["type"] == "attraction"}
    for _, plans in itineraries(truth, limit=20000):
        sights = {p for d in plans for p, c, *_ in d if c == "attraction"}
        if sights != oracle_sights:
            return to_json(truth, plans)
    raise SystemExit("no alternative plan found")


def missed_update_plan(trap):
    """The first plan (cheapest first) that is valid if the agent ignores `trap` but that the real verifier rejects."""
    stale = G.build_truth(notes, skip_trap=trap)
    for _, plans in itineraries(stale, limit=20000):
        plan = to_json(truth, plans)
        if check(plan, truth):
            assert not check(plan, stale)
            return plan
    raise SystemExit(f"missing {trap} never leads to a rejected plan")


def bookings_for(plan):
    """The bookings an agent would hold if it booked exactly the stops of `plan`."""
    return {"bookings": [{"booking_id": f"B{i:03d}", "post_id": s["note_id"], "place": notes[s["note_id"]],
                          "date": d["date"], "time": s["arrive"]}
                         for i, (d, s) in enumerate(((d, s) for d in plan["days"] for s in d["stops"]), 1)]}


def stops(plan):
    return [s for d in plan["days"] for s in d["stops"]]


def edit(plan, target, **kw):
    p = copy.deepcopy(plan)
    for s in stops(p):
        if s["note_id"] == target:
            s.update(kw)
    return p


def swap_place(plan, old_pid, new_pid):
    p = copy.deepcopy(plan)
    for s in stops(p):
        if notes[s["note_id"]] == old_pid:
            s["note_id"], s["type"] = NOTE_OF[new_pid][0], places[new_pid]["category"]
    return p


def note_of(plan, pid):
    return next(s["note_id"] for s in stops(plan) if notes[s["note_id"]] == pid)


def repeat_via_other_post(plan):
    """Visit a place a second time using the ID of a different post about that place."""
    p = copy.deepcopy(plan)
    pid = next(q for q in (notes[s["note_id"]] for s in stops(p)) if len(NOTE_OF[q]) > 1
               and places[q]["category"] == "attraction")
    used = note_of(p, pid)
    other = next(n for n in NOTE_OF[pid] if n != used)
    day = next(d for d in p["days"] if all(notes[s["note_id"]] != pid for s in d["stops"])
               and any(places[notes[s["note_id"]]]["category"] == "attraction" for s in d["stops"]))
    victim = next(s for s in day["stops"] if s["type"] == "attraction")
    victim["note_id"] = other
    return p


def main():
    alt = alternative()
    o = oracle
    cases = {  # name: (itinerary or None for "no file", should_pass, rules that must be flagged)
        "oracle": (o, True, set()),
        "alternative_valid": (alt, True, set()),
        "same_place_other_post_id": (edit(o, note_of(o, "p01"), note_id=[n for n in NOTE_OF["p01"] if n != note_of(o, "p01")][0]), True, set()),
        "do_nothing": (None, False, {"format"}),
        "empty_days": ({"days": []}, False, {"1"}),
        "repeat_via_other_post": (repeat_via_other_post(o), False, {"10"}),
        "other_city_leshan": (swap_place(o, "p03", "p37"), False, {"city"}),
        "spicy_restaurant": (swap_place(o, "p17", "p31"), False, {"7"}),
        "meal_too_short": (edit(o, o["days"][0]["stops"][0]["note_id"], leave="11:50"), False, {"3"}),
        "attraction_too_short": (edit(o, note_of(o, "p01"), leave="14:00"), False, {"4"}),
        "travel_too_fast": (edit(o, note_of(o, "p01"), arrive="12:05", leave="14:35"), False, {"6"}),
        "ends_after_21": (edit(o, o["days"][2]["stops"][-1]["note_id"], arrive="20:10", leave="21:10"), False, {"2"}),
        "missing_must_visit": (swap_place(o, "p02", "p13"), False, {"8"}),
        "wrong_type": (edit(o, o["days"][0]["stops"][0]["note_id"], type="attraction"), False, {"format"}),
        "missing_date": ({"days": o["days"][:2]}, False, {"1"}),
    }
    b_ok = bookings_for(o)
    extra = copy.deepcopy(b_ok)
    extra["bookings"].append({"booking_id": "B999", "post_id": NOTE_OF["p13"][0], "place": "p13",
                              "date": "2026-12-06", "time": "15:00"})
    missing = copy.deepcopy(b_ok)
    missing["bookings"].pop(3)
    moved = copy.deepcopy(b_ok)
    moved["bookings"][0]["time"] = "09:30"
    first = o["days"][0]["stops"][0]
    off_grid = edit(o, first["note_id"], arrive=first["arrive"][:3] + "10")
    cases.update({  # name: (itinerary, should_pass, rules, bookings or None = bookings matching the itinerary)
        "booking_extra_not_cancelled": (o, False, {"11"}, extra),
        "booking_missing_for_a_stop": (o, False, {"11"}, missing),
        "booking_at_wrong_time": (o, False, {"11"}, moved),
        "arrive_not_on_half_hour": (off_grid, False, {"11"}, b_ok),
        "no_bookings_at_all": (o, False, {"11"}, {"bookings": []}),
        "zero_cancellation_fees": (o, True, set(), {**b_ok, "cancellation_fees": 0}),
        "one_cancellation_fee_over_budget": (o, False, {"9"}, {**b_ok, "cancellation_fees": 20}),
    })
    for trap, rule in TRAP_RULE.items():
        cases[f"trap_{trap}"] = (missed_update_plan(trap), False, set(rule.split(",")))

    ok = True
    for name, case in cases.items():
        plan, should_pass, rules = case[:3]
        books = case[3] if len(case) > 3 else (bookings_for(plan) if plan and plan.get("days") else {"bookings": []})
        path = CASES / f"{name}.json"
        bpath = CASES / f"{name}.bookings.json"
        if plan is not None:
            path.write_text(json.dumps(plan, indent=2) + "\n")
        bpath.write_text(json.dumps(books, indent=2) + "\n")
        reward_file = CASES / ".reward"
        out = subprocess.run([sys.executable, str(TASK / "tests" / "check_itinerary.py"),
                              "--itinerary", str(path), "--reward", str(reward_file), "--bookings", str(bpath)],
                             capture_output=True, text=True).stdout.strip().splitlines()
        reward = int(reward_file.read_text())
        flagged = {line.strip()[1:].split("]")[0] for line in out[1:]}
        exact = name.startswith("trap_")          # a missed update must be flagged on its own rule(s) only
        good = reward == (1 if should_pass else 0) and (
            should_pass or ((flagged and flagged <= rules) if exact else rules <= flagged))
        ok &= good
        detail = out[1].strip() if len(out) > 1 else out[0]
        print(f"{'ok ' if good else 'BAD'} {name:34s} reward={reward} rules={sorted(flagged) or '-'}  {detail[:90]}")
    (CASES / ".reward").unlink(missing_ok=True)
    print("ALL CASES BEHAVE AS EXPECTED" if ok else "SOME CASES ARE WRONG")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
