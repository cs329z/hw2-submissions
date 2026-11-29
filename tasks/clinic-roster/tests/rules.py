"""Roster rules: hard-rule violations and soft cost of a roster for one instance."""
SHIFTS = "ELN"
START = {"E": 7, "L": 15, "N": 23}
END = {"E": 15, "L": 23, "N": 31}  # hours from the start of the shift's day
WEEKEND = (5, 6)  # day 0 is a Monday


def parse(inst: dict, out) -> dict:
    """Return {staff id: 28-char string} or raise ValueError."""
    days = inst["days"]
    ids = [s["id"] for s in inst["staff"]]
    if not isinstance(out, dict) or not set(ids) <= set(out):
        raise ValueError("output must map every staff id")
    for k in ids:
        v = out[k]
        if not isinstance(v, str) or len(v) != days or any(c not in "ELN-" for c in v):
            raise ValueError(f"{k}: must be a string of {days} characters from E, L, N, -")
    return out


def check(inst: dict, roster: dict) -> tuple[list[str], int]:
    """Return (hard violations, soft cost)."""
    days = inst["days"]
    bad, cost = [], 0
    for s in inst["staff"]:
        sid, row, hist = s["id"], roster[s["id"]], s["history"]
        full = hist + row
        h = len(hist)
        n = sum(c != "-" for c in row)
        if not s["min_shifts"] <= n <= s["max_shifts"]:
            bad.append(f"{sid}: {n} shifts, allowed {s['min_shifts']}-{s['max_shifts']}")
        for d in s["leave"]:
            if row[d] != "-":
                bad.append(f"{sid}: works on leave day {d}")
        run = night = 0
        for i, c in enumerate(full):
            run = run + 1 if c != "-" else 0
            night = night + 1 if c == "N" else 0
            if i < h:
                continue
            d = i - h
            p = full[i - 1]
            if c != "-" and p != "-" and START[c] + 24 - END[p] < 11:
                bad.append(f"{sid}: day {d} {p}->{c} rest under 11 h")
            if run > 5:
                bad.append(f"{sid}: day {d} is working day {run} in a row")
            if night > 3:
                bad.append(f"{sid}: day {d} is night {night} in a row")
            if c != "-" and p == "-" and full[i - 2] == "N":
                bad.append(f"{sid}: day {d} works on the second day after a night run")
        cost += 10 * sum(row[d] != "-" for d in s["off_requests"])
        if s["avoid_nights"]:
            cost += 6 * row.count("N")
        weekends = sum(any(row[w + k] != "-" for k in WEEKEND) for w in range(0, days, 7))
        cost += 15 * max(0, weekends - 2)
        for d in range(days - 1):
            if row[d] != "-" and full[h + d - 1] == "-" and row[d + 1] == "-":
                cost += 4
    for d in range(days):
        for c in SHIFTS:
            on = [s for s in inst["staff"] if roster[s["id"]][d] == c]
            if len(on) < inst["demand"][d][c]:
                bad.append(f"day {d} {c}: {len(on)} staff, need {inst['demand'][d][c]}")
            sen = sum(s["senior"] for s in on)
            if sen < inst["senior_demand"][d][c]:
                bad.append(f"day {d} {c}: {sen} seniors, need {inst['senior_demand'][d][c]}")
    return bad, cost
