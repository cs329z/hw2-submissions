"""Verifier for rednote-trip-planner.

Checks /app/itinerary.json against every rule in instruction.md, using only
/tests/ground_truth.json (the agent cannot see or modify it). Prints one line per
failed check and writes a binary reward: 1 if every check passes, otherwise 0.
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def minutes(hhmm):
    h, m = hhmm.split(":")
    if len(h) != 2 or len(m) != 2:
        raise ValueError(hhmm)
    h, m = int(h), int(m)
    if not (0 <= h <= 23 and 0 <= m <= 59):
        raise ValueError(hhmm)
    return 60 * h + m


def check(plan, truth, bookings=None, fees=0):
    """Return a list of failure messages; empty means the itinerary is valid.
    `bookings` is the list of the user's bookings at the end (rule 11); None skips that rule.
    `fees` is the total cancellation fees charged, which count toward the budget (rule 9)."""
    req = truth["request"]
    places, travel, note_place = truth["places"], truth["travel_min"], truth["notes"]
    fails = []

    def fail(rule, msg):
        fails.append(f"[{rule}] {msg}")

    # ---- Output format -------------------------------------------------------------
    if not isinstance(plan, dict) or not isinstance(plan.get("days"), list):
        return ["[format] top level must be an object with a 'days' list"]
    days = []
    for i, day in enumerate(plan["days"]):
        if not isinstance(day, dict) or not isinstance(day.get("date"), str) or not isinstance(day.get("stops"), list):
            fail("format", f"day #{i + 1} must have a 'date' string and a 'stops' list")
            continue
        stops = []
        for j, s in enumerate(day["stops"]):
            where = f"{day['date']} stop #{j + 1}"
            if not isinstance(s, dict) or not {"note_id", "type", "arrive", "leave"} <= set(s):
                fail("format", f"{where} must have note_id, type, arrive and leave")
                continue
            nid = s["note_id"]
            if nid not in note_place:
                fail("format", f"{where}: '{nid}' is not a saved post")
                continue
            pid = note_place[nid]
            try:
                a, b = minutes(s["arrive"]), minutes(s["leave"])
            except (ValueError, AttributeError):
                fail("format", f"{where}: times must be HH:MM")
                continue
            if a >= b:
                fail("format", f"{where}: arrive must be before leave")
            if s["type"] != places[pid]["category"]:
                fail("format", f"{where}: {nid} is a {places[pid]['category']}, not '{s['type']}'")
            stops.append(dict(id=pid, arrive=a, leave=b, arrive_str=s["arrive"], name=places[pid]["name"], where=where))
        days.append((day["date"], stops))
    if fails:
        return fails

    # ---- Rule 1: dates ---------------------------------------------------------------
    dates = [d for d, _ in days]
    if sorted(dates) != sorted(req["dates"]):
        fail(1, f"dates must be exactly {req['dates']}, got {dates}")

    all_ids = []
    total_cost = 0
    for date, stops in days:
        try:
            weekday = dt.date.fromisoformat(date).weekday()
        except ValueError:
            fail(1, f"'{date}' is not a valid date")
            continue

        # Stops must be in time order (also implied by the travel rule).
        for prev, nxt in zip(stops, stops[1:]):
            if nxt["arrive"] < prev["leave"]:
                fail(6, f"{nxt['where']}: arrives before the previous stop ends (stops must be in time order)")

        # ---- Rule 2: daily window -----------------------------------------------------
        if stops and stops[-1]["leave"] > minutes(req["day_end"]):
            fail(2, f"{date}: last stop ends after {req['day_end']}")

        # ---- Rule 3: meals ---------------------------------------------------------
        meals = [s for s in stops if places[s["id"]]["category"] == "restaurant"]
        if len(meals) != 2:
            fail(3, f"{date}: needs exactly 2 restaurant stops, found {len(meals)}")
        else:
            lunch, dinner = sorted(meals, key=lambda s: s["arrive"])
            lo, hi = map(minutes, req["lunch_start"])
            if not lo <= lunch["arrive"] <= hi:
                fail(3, f"{date}: lunch at {lunch['name']} must start between {req['lunch_start'][0]} and {req['lunch_start'][1]}")
            lo, hi = map(minutes, req["dinner_start"])
            if not lo <= dinner["arrive"] <= hi:
                fail(3, f"{date}: dinner at {dinner['name']} must start between {req['dinner_start'][0]} and {req['dinner_start'][1]}")
        for m in meals:
            if m["leave"] - m["arrive"] < req["meal_min"]:
                fail(3, f"{m['where']}: meal at {m['name']} is shorter than {req['meal_min']} minutes")

        # ---- Rule 4: attractions ------------------------------------------------------
        sights = [s for s in stops if places[s["id"]]["category"] == "attraction"]
        if len(sights) < req["min_attractions_per_day"]:
            fail(4, f"{date}: needs at least {req['min_attractions_per_day']} attractions, found {len(sights)}")
        for s in sights:
            need = places[s["id"]]["visit_min"]
            if s["leave"] - s["arrive"] < need:
                fail(4, f"{s['where']}: {s['name']} needs at least {need} minutes")

        for s in stops:
            p = places[s["id"]]
            # ---- City (reading rules) -------------------------------------------------
            if p["city"] != req["city"]:
                fail("city", f"{s['where']}: {s['name']} is in {p['city']}, not {req['city']}")
            # ---- Rule 5: opening hours ------------------------------------------------
            if p["closed_permanently"]:
                fail(5, f"{s['where']}: {s['name']} has closed permanently")
            elif not any(minutes(o) <= s["arrive"] and s["leave"] <= minutes(c)
                         for o, c in p["hours"][str(weekday)]):
                fail(5, f"{s['where']}: {s['name']} is not open for the whole stop on {date}")
            # ---- Rule 7: dietary needs ------------------------------------------------
            if p["category"] == "restaurant" and weekday not in p["non_spicy_days"]:
                fail(7, f"{s['where']}: {s['name']} cannot serve a non-spicy meal on {date}")
            total_cost += p["price"]
            all_ids.append(s["id"])

        # ---- Rule 6: travel time ------------------------------------------------------
        prev_id, prev_leave = "hotel", minutes(req["day_start"])
        for s in stops:
            need = travel[prev_id][s["id"]]
            if s["arrive"] - prev_leave < need:
                src = "the hotel" if prev_id == "hotel" else places[prev_id]["name"]
                fail(6, f"{s['where']}: needs {need} min from {src}, only {s['arrive'] - prev_leave} min allowed")
            prev_id, prev_leave = s["id"], s["leave"]

    # ---- Rule 8: must-visit -----------------------------------------------------------
    for pid in req["must_visit"]:
        if pid not in all_ids:
            fail(8, f"must-visit place {places[pid]['name']} is missing")

    # ---- Rule 9: budget ---------------------------------------------------------------
    if total_cost + fees > req["budget"]:
        extra = f" + {fees} CNY cancellation fees" if fees else ""
        fail(9, f"total cost {total_cost} CNY{extra} exceeds the budget of {req['budget']} CNY")

    # ---- Rule 11: bookings ----------------------------------------------------------------
    if bookings is not None:
        step = req.get("slot_minutes", 1)
        wanted = []
        for date, stops in days:
            for s in stops:
                if s["arrive"] % step:
                    fail(11, f"{s['where']}: arrive {s['arrive_str']} is not on the hour or half hour")
                wanted.append((s["id"], date, s["arrive_str"], s["name"], s["where"]))
        held = [(note_place.get(b.get("post_id")), b.get("date"), b.get("time")) for b in bookings]
        for pid, date, t, name, where in wanted:
            if (pid, date, t) in held:
                held.remove((pid, date, t))
            else:
                fail(11, f"{where}: no booking for {name} on {date} at {t}")
        for pid, date, t in held:
            fail(11, f"extra booking not in the itinerary: {places.get(pid, {}).get('name', pid)} on {date} at {t}")

    # ---- Rule 10: no repeats ------------------------------------------------------------
    for pid in sorted({i for i in all_ids if all_ids.count(i) > 1}):
        fail(10, f"{places[pid]['name']} appears more than once")

    return fails


def load_bookings(source):
    """Return (bookings, cancellation_fees) from the booking service URL or a JSON file."""
    if source.startswith("http"):
        import time
        import urllib.request
        for attempt in range(10):
            try:
                with urllib.request.urlopen(source, timeout=10) as r:
                    data = json.loads(r.read().decode("utf-8"))
                break
            except OSError:
                if attempt == 9:
                    raise
                time.sleep(1)
    else:
        data = json.loads(Path(source).read_text())
    return data["bookings"], int(data.get("cancellation_fees", 0))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--itinerary", default="/app/itinerary.json")
    ap.add_argument("--truth", default=str(HERE / "ground_truth.json"))
    ap.add_argument("--reward", default="/logs/verifier/reward.txt")
    ap.add_argument("--bookings", default="http://api:8080/bookings",
                    help="URL of the booking service, or a JSON file with {'bookings': [...]}")
    args = ap.parse_args()

    truth = json.loads(Path(args.truth).read_text())
    try:
        bookings, fees = load_bookings(args.bookings)
    except Exception as e:  # noqa: BLE001 — any failure to read bookings must give reward 0, not crash
        bookings, fees, fails = None, 0, [f"[11] could not read the user's bookings from {args.bookings}: {e}"]
    else:
        fails = []
    try:
        plan = json.loads(Path(args.itinerary).read_text())
        if bookings is not None:
            fails = check(plan, truth, bookings, fees)
    except FileNotFoundError:
        fails = [f"[format] {args.itinerary} does not exist"]
    except json.JSONDecodeError as e:
        fails = [f"[format] {args.itinerary} is not valid JSON: {e}"]

    if fails:
        print(f"FAIL: {len(fails)} problem(s)")
        for f in fails:
            print("  " + f)
    else:
        print("PASS: the itinerary satisfies every rule")
    reward = 0 if fails else 1
    out = Path(args.reward)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(f"{reward}\n")
    return reward


if __name__ == "__main__":
    main()
    sys.exit(0)
