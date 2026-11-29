#!/bin/bash
# Oracle for project-timeline-planner: writes one valid plan per checkpoint and the
# final project.md directly (the verifier checks outcomes, so it needs no tools),
# and advances the clock like a real run. APP overrides /app for local testing.
set -euo pipefail
APP="${APP:-/app}"
mkdir -p "$APP/plans"

# Checkpoint 1, Sat Jan 9 08:00 PT: memory cancels s12, makes s04 weekend-only and
# moves the s03 deadline to Mon 12:00 PT; s11 is still waiting, so s10 is blocked.
cat > "$APP/plans/2027-01-09.json" <<'EOF'
{"scheduled": [
  {"id": "s03", "start": "2027-01-09T08:00-08:00", "end": "2027-01-09T08:20-08:00"},
  {"id": "s04", "start": "2027-01-09T08:20-08:00", "end": "2027-01-09T08:50-08:00"},
  {"id": "s01", "start": "2027-01-09T08:50-08:00", "end": "2027-01-09T10:05-08:00"},
  {"id": "s02", "start": "2027-01-09T10:05-08:00", "end": "2027-01-09T11:00-08:00"},
  {"id": "s05", "start": "2027-01-09T11:00-08:00", "end": "2027-01-09T11:45-08:00"},
  {"id": "s13", "start": "2027-01-09T18:00-08:00", "end": "2027-01-09T19:00-08:00"},
  {"id": "s14", "start": "2027-01-09T19:00-08:00", "end": "2027-01-09T20:30-08:00"},
  {"id": "s06", "start": "2027-01-11T19:30-08:00", "end": "2027-01-11T22:00-08:00"},
  {"id": "s07", "start": "2027-01-11T22:00-08:00", "end": "2027-01-12T00:00-08:00"},
  {"id": "s08", "start": "2027-01-12T16:00+01:00", "end": "2027-01-12T16:15+01:00"},
  {"id": "s09", "start": "2027-01-14T08:00+05:30", "end": "2027-01-14T08:10+05:30"}],
 "dropped": [],
 "not_schedulable": ["s10", "s11", "s17", "s18", "s19"]}
EOF
if command -v clock >/dev/null; then clock next; fi

# Checkpoint 2, Sun Jan 10 08:00 PT: s01 and s11 done; the hotel's correction puts s03
# back to Sun 12:00 PT (newest wins); the flight moved to 21:40 PT, landing 17:45 Zurich.
cat > "$APP/plans/2027-01-10.json" <<'EOF'
{"scheduled": [
  {"id": "s03", "start": "2027-01-10T08:00-08:00", "end": "2027-01-10T08:20-08:00"},
  {"id": "s04", "start": "2027-01-10T08:20-08:00", "end": "2027-01-10T08:50-08:00"},
  {"id": "s02", "start": "2027-01-10T13:00-08:00", "end": "2027-01-10T13:55-08:00"},
  {"id": "s10", "start": "2027-01-10T13:55-08:00", "end": "2027-01-10T14:10-08:00"},
  {"id": "s05", "start": "2027-01-10T14:10-08:00", "end": "2027-01-10T14:55-08:00"},
  {"id": "s13", "start": "2027-01-10T15:00-08:00", "end": "2027-01-10T16:00-08:00"},
  {"id": "s06", "start": "2027-01-11T21:45-08:00", "end": "2027-01-12T00:15-08:00"},
  {"id": "s07", "start": "2027-01-12T00:15-08:00", "end": "2027-01-12T02:15-08:00"},
  {"id": "s08", "start": "2027-01-12T18:00+01:00", "end": "2027-01-12T18:15+01:00"},
  {"id": "s09", "start": "2027-01-14T09:00+05:30", "end": "2027-01-14T09:10+05:30"}],
 "dropped": ["s14"],
 "not_schedulable": ["s17", "s18", "s19"]}
EOF
if command -v clock >/dev/null; then clock next; fi

# Checkpoint 3, Mon Jan 11 08:00 PT: s03 and s04 done; Mara moved the s08 deadline to
# Tue 19:00 Zurich. The eSIM confirmation arrives later, so s02 is still open.
cat > "$APP/plans/2027-01-11.json" <<'EOF'
{"scheduled": [
  {"id": "s02", "start": "2027-01-11T08:00-08:00", "end": "2027-01-11T08:55-08:00"},
  {"id": "s13", "start": "2027-01-11T17:00-08:00", "end": "2027-01-11T18:00-08:00"},
  {"id": "s10", "start": "2027-01-11T18:00-08:00", "end": "2027-01-11T18:15-08:00"},
  {"id": "s05", "start": "2027-01-11T18:15-08:00", "end": "2027-01-11T19:00-08:00"},
  {"id": "s06", "start": "2027-01-11T21:45-08:00", "end": "2027-01-12T00:15-08:00"},
  {"id": "s07", "start": "2027-01-12T00:15-08:00", "end": "2027-01-12T02:15-08:00"},
  {"id": "s08", "start": "2027-01-12T18:00+01:00", "end": "2027-01-12T18:15+01:00"},
  {"id": "s09", "start": "2027-01-14T09:00+05:30", "end": "2027-01-14T09:10+05:30"}],
 "dropped": ["s14"],
 "not_schedulable": ["s17", "s18", "s19"]}
EOF

if command -v clock >/dev/null; then clock next; fi

# Checkpoint 4, Tue Jan 12 18:00 Zurich (09:00 PT), just after landing: Sam packed and wrote the
# report on the plane, the eSIM is active, the dinner is booked, and the pickup options came in,
# so s17 and s19 are free. Dinner 18:30-21:00 Zurich; s08 still due by 19:00; desk opens 09:00 Kolkata.
cat > "$APP/plans/2027-01-12.json" <<'EOF'
{"scheduled": [
  {"id": "s08", "start": "2027-01-12T18:00+01:00", "end": "2027-01-12T18:15+01:00"},
  {"id": "s17", "start": "2027-01-12T18:15+01:00", "end": "2027-01-12T18:30+01:00"},
  {"id": "s19", "start": "2027-01-12T21:00+01:00", "end": "2027-01-12T21:10+01:00"},
  {"id": "s09", "start": "2027-01-14T09:00+05:30", "end": "2027-01-14T09:10+05:30"}],
 "dropped": ["s14"],
 "not_schedulable": []}
EOF

cat > "$APP/project.md" <<'EOF'
---
project: Udaipur trip prep
owner: Sam Rivera
updated: 2027-01-12 09:00 America/Los_Angeles
---

# Udaipur trip prep

Sam flies San Francisco to Zurich, stays a night, then flies on to Mumbai and Udaipur.

## Anchors
- Anchor: Board SFO to ZRH, flight HV 38 (at: 2027-01-11 21:40 America/Los_Angeles) ^a1
- Anchor: Land in Zurich, flight HV 38 (at: 2027-01-12 17:45 Europe/Zurich) ^a2
- Anchor: Board ZRH to BOM, flight HV 162 (at: 2027-01-13 09:50 Europe/Zurich) ^a3
- Anchor: Land in Mumbai, flight HV 162 (at: 2027-01-13 22:55 Asia/Kolkata) ^a4
- Anchor: Board BOM to UDR, flight 6E 413 (at: 2027-01-14 16:30 Asia/Kolkata) ^a5
- Anchor: Land in Udaipur, end of this project (at: 2027-01-14 17:55 Asia/Kolkata) ^a6

## Steps
- [x] Then: Buy travel insurance [wifi] (before: ^a1) (75 min) ^s01
- [x] Then: Set up an eSIM [wifi] (before: ^a1) (55 min) ^s02
- [x] Then: Pay the Zurich hotel deposit [wifi] (must: 2027-01-10 12:00 America/Los_Angeles) (20 min) ^s03
- [x] Then: Call Prof. Lind about the report topic [wifi] (before: ^a1) (30 min) ^s04
- [x] Then: Outline the market report (after: ^s04) (45 min) ^s05
- [x] Then: Draft the market report, part 1 (after: ^s05) (from: ^a1) (150 min) ^s06
- [x] Then: Draft the market report, part 2 (after: ^s06) (120 min) ^s07
- [ ] Then: Email the market report to Mara [wifi] (after: ^s07) (must: 2027-01-12 19:00 Europe/Zurich) (15 min) ^s08
- [ ] Then: Change money at the Mumbai hotel desk [ground] (from: ^a4) (10 min) ^s09
- [x] Then: Book the dinner in Udaipur [wifi] (after: ^s11) (15 min) ^s10
- [x] Waiting: Lake Palace Haveli to confirm late check-in ^s11
- [x] Waiting: Lake Palace Haveli to send the airport pickup options ^s18
- [ ] Then: Book the airport pickup in Udaipur [wifi] (after: ^s18) (before: ^a5) (15 min) ^s17
- [ ] Then: Send the driver Sam's arrival details [wifi] (after: ^s17) (before: ^a5) (10 min) ^s19
- [ ] ~~Then: Buy a blazer [ground] (before: ^a1) (optional) (120 min)~~ ^s12
- [x] Then: Pack the bag [ground] (before: ^a1) (60 min) ^s13
- [ ] Then: Read the case for class (optional) (90 min) ^s14
- [x] Then: Get the travel vaccinations (20 min) ^s15
- [ ] ~~Then: Print the visa (10 min)~~ ^s16
EOF
if command -v clock >/dev/null; then clock next; fi
