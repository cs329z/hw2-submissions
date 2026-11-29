#!/bin/bash
set -eu
cat > /app/availability.py <<'PY'
import json
import sys

PROFILES = {'Lake': (15, 0, ((10, 10), (0, 0), (5, 20))), 'Hill': (10, 3, ((7, 4), (0, 8), (12, 16))), 'Park': (12, 5, ((4, 11), (3, 0), (14, 9))), 'Pier': (20, 7, ((8, 6), (2, 5), (11, 19)))}

def intervals(attendee, padding):
    offset = attendee["offset"]
    working = []
    for start, end in sorted(attendee["windows"]):
        start, end = start - offset, end - offset
        if working and start <= working[-1][1]:
            working[-1] = (working[-1][0], max(end, working[-1][1]))
        else:
            working.append((start, end))
    blocked = []
    for start, end, status in attendee["events"]:
        if status in padding:
            left, right = padding[status]
            blocked.append((start - offset - left, end - offset + right))
    return attendee["role"], working, blocked

def available(start, end, working, blocked):
    return (
        any(a <= start and end <= b for a, b in working)
        and all(end <= a or start >= b for a, b in blocked)
    )

def run(request):
    grid, anchor, values = PROFILES[request["office"]]
    padding = dict(zip(("busy","tentative","travel"),values))
    lead, tail = padding["busy"]
    calendars = [intervals(person, padding) for person in request["attendees"]]
    bookings = {}
    waiting = {}

    def fits(slot, ignore=None):
        start, end, room, kit = slot
        if (start - anchor) % grid or any(
            role == "required" and not available(start, end, working, blocked)
            for role, working, blocked in calendars
        ):
            return False
        for other, (a, b, other_room, other_kit) in bookings.items():
            if other == ignore:
                continue
            if room == other_room and start < b + tail and a - lead < end:
                return False
            if kit and other_kit and start < b and a < end:
                return False
        return True

    def promote():
        for key, (slot, conflict) in list(waiting.items()):
            if not conflict and fits(slot):
                bookings[key] = slot
                del waiting[key]

    for op in request["operations"]:
        action, key = op["action"], op["id"]
        if action in ("book", "join", "move"):
            start = op["start"]
            slot = (start, start + op["duration"], op["room"], op["kit"])
            if key in waiting or (key in bookings) != (action == "move"):
                continue
            if action == "join":
                waiting[key] = (slot, op["conflict"])
            elif fits(slot, ignore=key):
                bookings[key] = slot
            else:
                continue
        elif action == "conflict":
            if key not in waiting:
                continue
            waiting[key] = (waiting[key][0], op["value"])
        elif action == "cancel":
            if key not in waiting and key not in bookings:
                continue
            waiting.pop(key, None)
            bookings.pop(key, None)
        promote()
    return {
        "confirmed": sorted(bookings),
        "waiting": list(waiting),
        "slots": {key: list(slot[:2]) for key, slot in bookings.items()},
    }

json.dump(run(json.load(sys.stdin)), sys.stdout)
PY
