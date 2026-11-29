"""Weekly gross pay engine for the Brackenridge pay policy HR-PAY-04, revision 8.

    from paycalc import compute
    result = compute(timecard)      # one timecard dict in, one result dict out (docs/io_schema.md)

compute() raises ValueError for a timecard that does not satisfy the guarantees listed in
docs/io_schema.md, and RuntimeError when it is called more than CALL_BUDGET times in one process.
"""
import copy as _copy
from datetime import datetime as _dt, timedelta as _td

CALL_BUDGET = 200


def _validate(tc):
    def bad(msg):
        raise ValueError("timecard outside the guarantees of io_schema.md: " + msg)

    if not isinstance(tc, dict):
        bad("not an object")
    for key in ("id", "week_start", "base_rate_cents", "rate_change", "schedule", "holidays", "shifts"):
        if key not in tc:
            bad("missing field " + key)
    try:
        ws = _dt.strptime(tc["week_start"], "%Y-%m-%d")
    except (TypeError, ValueError):
        bad("week_start")
    if ws.weekday() != 0:
        bad("week_start is not a Monday")

    def rate_ok(r):
        return isinstance(r, int) and not isinstance(r, bool) and r > 0 and r % 8 == 0

    if not rate_ok(tc["base_rate_cents"]):
        bad("base_rate_cents")
    if tc["schedule"] not in ("standard", "compressed"):
        bad("schedule")
    days = [(ws + _td(days=i)).strftime("%Y-%m-%d") for i in range(7)]
    change = tc["rate_change"]
    if change is not None:
        if not isinstance(change, dict) or change.get("effective") not in days[1:]:
            bad("rate_change.effective must be Tuesday to Sunday of the pay week")
        if not rate_ok(change.get("base_rate_cents")):
            bad("rate_change.base_rate_cents")
    holidays = tc["holidays"]
    if not isinstance(holidays, list) or len(set(holidays)) != len(holidays) or any(h not in days for h in holidays):
        bad("holidays")
    if not isinstance(tc["shifts"], list):
        bad("shifts")
    previous_out = None
    for shift in tc["shifts"]:
        for key in ("in", "out", "call_in", "meal_waiver", "training"):
            if not isinstance(shift, dict) or key not in shift:
                bad("shift field " + key)
        for key in ("call_in", "meal_waiver", "training"):
            if not isinstance(shift[key], bool):
                bad("shift field %s must be a boolean" % key)
        try:
            a = int((_dt.strptime(shift["in"], "%Y-%m-%dT%H:%M") - ws).total_seconds()) // 60
            b = int((_dt.strptime(shift["out"], "%Y-%m-%dT%H:%M") - ws).total_seconds()) // 60
        except (TypeError, ValueError):
            bad("punch format")
        if a < 0 or b > 7 * 1440 - 1:
            bad("punch outside Monday 00:00 to Sunday 23:59")
        if not 1 <= b - a <= 960:
            bad("out must be 1 minute to 16 hours after in")
        if previous_out is not None and a < previous_out + 45:
            bad("shifts must be in chronological order and at least 45 minutes apart")
        previous_out = b


# ---------------------------------------------------------------------------- engine
"""Weekly gross pay calculator for HR-PAY-04 rev. 8 (minute-by-minute reference)."""
import json
import sys
from datetime import datetime

DAY = 1440
WEEKLY_LIMIT = 40 * 60
NIGHT_ADD = 240
WEEKEND_ADD = 160


def to_minutes(stamp, week_start):
    dt = datetime.strptime(stamp, "%Y-%m-%dT%H:%M")
    return int((dt - week_start).total_seconds()) // 60


def round_quarter(m):
    q, r = divmod(m, 15)
    return (q + 1) * 15 if r >= 8 else q * 15


def in_night_window(m):
    tod = m % DAY
    return tod >= 22 * 60 or tod < 6 * 60


def _engine_compute(tc):
    week_start = datetime.strptime(tc["week_start"], "%Y-%m-%d")
    old_rate = tc["base_rate_cents"]
    change = tc.get("rate_change")
    if change:
        change_at = (datetime.strptime(change["effective"], "%Y-%m-%d") - week_start).days * DAY
        new_rate = change["base_rate_cents"]
    else:
        change_at = None
        new_rate = old_rate

    def base_at(m):
        return new_rate if change_at is not None and m >= change_at else old_rate

    first_limit = 600 if tc["schedule"] == "compressed" else 480
    second_limit = 720
    holiday_days = {
        (datetime.strptime(h, "%Y-%m-%d") - week_start).days for h in tc["holidays"]
    }

    # sections 2 and 3: rounding, void shifts, meal breaks
    shifts = []
    for raw in tc["shifts"]:
        start = round_quarter(to_minutes(raw["in"], week_start))
        end = round_quarter(to_minutes(raw["out"], week_start))
        if start == end:
            continue
        length = end - start
        breaks = []
        if length > 360 and not (raw["meal_waiver"] and length <= 480):
            breaks.append((start + 240, start + 270))
        if length > 660:
            breaks.append((start + 540, start + 570))
        paid = [m for m in range(start, end) if not any(a <= m < b for a, b in breaks)]
        shifts.append(
            {
                "start": start,
                "end": end,
                "paid": paid,
                "break_minutes": 30 * len(breaks),
                "call_in": bool(raw["call_in"]),
                "training": bool(raw["training"]),
            }
        )
    shifts.sort(key=lambda s: s["start"])

    days_with_pay = {m // DAY for s in shifts if not s["training"] for m in s["paid"]}

    # rule 5.2: holiday shifts
    days_with_holiday_shift = set()
    for s in shifts:
        on_holiday = sum(1 for m in s["paid"] if m // DAY in holiday_days)
        total = len(s["paid"])
        s["holiday"] = not s["training"] and (
            2 * on_holiday > total
            or (2 * on_holiday == total and s["start"] // DAY in holiday_days)
        )
        if s["holiday"]:
            days_with_holiday_shift |= {m // DAY for m in s["paid"]}
    seventh_day = len(days_with_pay) == 7
    allowance_days = sorted(holiday_days - days_with_holiday_shift)
    pending_credit = list(allowance_days)

    # section 4 and 5: pay levels, stored as twice the multiplier (2, 3, 4, 5)
    day_count = {}
    straight_total = 0
    level_minutes = {2: 0, 3: 0, 4: 0, 5: 0}
    night_minutes = 0
    weekend_minutes = 0
    worked_num = 0  # in units of cents / 120
    topup = 0
    for s in shifts:
        night_in_shift = sum(1 for m in s["paid"] if in_night_window(m))
        qualifies = night_in_shift >= 120 and not s["training"]
        shift_num = 0
        for m in s["paid"]:
            d = m // DAY
            while pending_credit and pending_credit[0] * DAY <= m:
                pending_credit.pop(0)
                straight_total += 480
            done = day_count.get(d, 0)
            if seventh_day and d == 6:
                level = 3 if done < 480 else 4
            elif done < first_limit:
                if straight_total < WEEKLY_LIMIT:
                    level = 2
                    straight_total += 1
                else:
                    level = 3
            elif done < second_limit:
                level = 3
            else:
                level = 4
            day_count[d] = done + 1
            if s["training"]:
                level = 2
            elif s["holiday"]:
                level = 5 if level == 4 else 4
            elif s["call_in"] and level == 2:
                level = 3
            rate = base_at(m)
            if qualifies and in_night_window(m):
                rate += NIGHT_ADD
                night_minutes += 1
            elif d >= 5 and not s["training"]:
                rate += WEEKEND_ADD
                weekend_minutes += 1
            level_minutes[level] += 1
            shift_num += rate * level
        worked_num += shift_num
        if s["call_in"]:
            guarantee_num = 4 * base_at(s["start"]) * 120
            if shift_num < guarantee_num:
                assert (guarantee_num - shift_num) % 120 == 0
                topup += (guarantee_num - shift_num) // 120

    # section 9 and 10: premiums between consecutive shifts
    split_days = set()
    short_rest_minutes = 0
    short_rest_num = 0
    for prev, cur in zip(shifts, shifts[1:]):
        gap = cur["start"] - prev["end"]
        same_day = prev["start"] // DAY == cur["start"] // DAY
        if same_day:
            if gap > 120 and not prev["call_in"] and not cur["call_in"]:
                split_days.add(cur["start"] // DAY)
        elif gap < 540 and not cur["holiday"]:
            limit = prev["end"] + 540
            for m in cur["paid"]:
                if m < limit:
                    short_rest_minutes += 1
                    short_rest_num += base_at(m)

    assert worked_num % 120 == 0
    assert short_rest_num % 120 == 0
    worked_pay = worked_num // 120
    split_premium = sum(base_at(d * DAY) for d in split_days)
    short_rest_premium = short_rest_num // 120
    allowance = sum(8 * base_at(d * DAY) for d in allowance_days)
    paid_minutes = sum(len(s["paid"]) for s in shifts)

    return {
        "id": tc["id"],
        "paid_minutes": paid_minutes,
        "meal_break_minutes": sum(s["break_minutes"] for s in shifts),
        "minutes_at_1_0": level_minutes[2],
        "minutes_at_1_5": level_minutes[3],
        "minutes_at_2_0": level_minutes[4],
        "minutes_at_2_5": level_minutes[5],
        "night_rate_minutes": night_minutes,
        "weekend_rate_minutes": weekend_minutes,
        "short_rest_minutes": short_rest_minutes,
        "worked_pay_cents": worked_pay,
        "call_in_topup_cents": topup,
        "split_shift_premium_cents": split_premium,
        "short_rest_premium_cents": short_rest_premium,
        "holiday_allowance_cents": allowance,
        "gross_cents": worked_pay + topup + split_premium + short_rest_premium + allowance,
    }


# ---------------------------------------------------------------------------- public entry point
def _limited(engine, budget=CALL_BUDGET):
    calls = 0

    def run(timecard):
        nonlocal calls
        calls += 1
        if calls > budget:
            raise RuntimeError("call budget exceeded: compute() may be called at most %d times per process" % budget)
        _validate(timecard)
        return engine(_copy.deepcopy(timecard))

    return run


_engine_compute = _limited(_engine_compute)


def compute(timecard):
    """Return the result object of docs/io_schema.md for one timecard."""
    return _engine_compute(timecard)
