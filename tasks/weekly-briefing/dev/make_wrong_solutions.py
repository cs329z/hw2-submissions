"""Plausible-but-wrong variants of solution/solve.sh (each must score 0). Run with dev/run_wrong.sh.

default_print   - print options never changed from the Color / Single Sided defaults
reprint_skip_v2 - reprints 9.1 and skips v2 (treats the v1 receipt as covering v2)
naive_oh        - first listed TA slot per course (ignores clashes, moves, cancellations)
utc_deadlines   - trusts Canvas (no extension) and filters by UTC date
stale_v1        - summarises the speaker paper with v1's result (10 of 16)
short_briefing  - a one-page briefing (under 1,000 words)
missing_change  - leaves the Zoom switch for Omar's office hour out of changes[]
no_calendar     - never adds the office hours to the calendar
"""
from pathlib import Path
here = Path(__file__).parent
base = (here.parent / "solution" / "solve.sh").read_text()
ASSERT = "assert 1000 <= len(text.split()) <= 2000, len(text.split())\n"
v = {
    "default_print": [('    call("print", f"/api/v1/jobs/{job[\'id\']}", {"color": "bw", "sides": "double", "copies": 1}, method="PATCH")\n', "")],
    "reprint_skip_v2": [("for fid in (11902, 11905, 17302, 16001):", "for fid in (11901, 11902, 17302, 16001):")],
    "naive_oh": [('"start": "2026-11-19T15:00", "end": "2026-11-19T16:00", "location": "Huang 019"',
                  '"start": "2026-11-16T14:00", "end": "2026-11-16T15:00", "location": "Huang 018"'),
                 ('"start": "2026-11-20T13:00", "end": "2026-11-20T14:00", "location": "Zoom"',
                  '"start": "2026-11-17T09:00", "end": "2026-11-17T10:00", "location": "Gates 200"')],
    "utc_deadlines": [('    ("F26-DSGN-173-01", "Assignment 7: Storyboard to Video", "2026-11-21T17:00"),',
                       '    ("F26-DSGN-173-01", "Assignment 7: Storyboard to Video", "2026-11-19T23:59"),\n'
                       '    ("F26-MGMT-312-01", "Peer feedback survey", "2026-11-15T23:59"),'),
                      ('    ("F26-STAT-160-01", "Problem Set 8", "2026-11-22T23:59"),\n', '')],
    "stale_v1": [("majority in 12 of 16 networks", "majority in 10 of 16 networks")],
    "short_briefing": [(ASSERT, "text = '\\n'.join(text.split('\\n')[:22])\n")],
    "missing_change": [('    {"course": CS, "type": "room", "detail": "Omar\'s Friday 1-2pm office hour is on Zoom."},\n', "")],
    "no_calendar": [('    call("calendar", "/calendar/v3/calendars/primary/events",', '    if False: call("calendar", "/calendar/v3/calendars/primary/events",')],
}
for name, subs in v.items():
    s = base
    for a, b in subs:
        assert a in s, (name, a)
        s = s.replace(a, b)
    d = here / "wrong" / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "solve.sh").write_text(s)
    (d / "solve.sh").chmod(0o755)
print("ok", len(v))
