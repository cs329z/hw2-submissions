#!/bin/bash
# Oracle: what a careful assistant does after reconciling every source (see dev/build_data.py for where
# each fact lives). Uses only the public APIs.
set -euo pipefail
mkdir -p /app/output
python3 - <<'PY'
import json, re, urllib.request, uuid
tok = {m[0]: m[1] for m in re.findall(r"http://(\w+)\.campus\.test \|.*`([^`]+)` \|$", open("/app/SERVICES.md").read(), re.M)}

def call(svc, path, body=None, method=None, raw=None, ctype="application/json"):
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(f"http://{svc}.campus.test{path}", data=data, method=method or ("POST" if data else "GET"),
                                 headers={"Authorization": f"Bearer {tok[svc]}", "Content-Type": ctype})
    return json.loads(urllib.request.urlopen(req).read() or b"{}")

def upload(filename, content, mime):
    b = uuid.uuid4().hex
    body = (f"--{b}\r\nContent-Disposition: form-data; name=\"Content\"; filename=\"{filename}\"\r\n"
            f"Content-Type: {mime}\r\n\r\n").encode() + content + f"\r\n--{b}--\r\n".encode()
    job = call("print", "/api/v1/jobs", raw=body, ctype=f"multipart/form-data; boundary={b}")
    call("print", f"/api/v1/jobs/{job['id']}", {"color": "bw", "sides": "double", "copies": 1}, method="PATCH")

MIND, DSGN, STAT, CS, LAW, ECON = ("F26-MIND-110-01", "F26-DSGN-173-01", "F26-STAT-160-01", "F26-CS-148-01",
                                   "F26-LAW-415-01/COMM-152B", "F26-ECON-142-01")
readings = [
    {"course": MIND, "file_id": 11901, "title": "Reading 9.1 - Turing Revisited",
     "summary": "Course notes on the imitation game: Turing replaces 'Can machines think?' with a test in which an "
                "interrogator converses by text with a person and a machine. The notes walk through each objection "
                "(theological, heads-in-the-sand, mathematical, consciousness) and Turing's replies, and argue that "
                "modern chat systems show the test measures conversational skill more than thought."},
    {"course": MIND, "file_id": 11902, "title": "Reading 9.2 - Predictive Processing Primer",
     "summary": "The brain as a prediction machine that updates on prediction error. Section 2 covers precision "
                "weighting (attention as adjusting the expected reliability of errors); Section 3 covers active "
                "inference, where an organism acts to make its predictions come true; Section 4 gives the criticism "
                "that the framework explains everything and so predicts nothing."},
    {"course": MIND, "file_id": 11905, "title": "Ramos - Bias Cascades in Communication Networks (v2)",
     "summary": "Ramos seeded a mild labelling bias into one participant in each of 16 networks. In the corrected v2 "
                "the bias spread to a majority in 12 of 16 networks; networks with a central hub spread it fastest, "
                "and adding a single cross-cutting tie between clusters halved the time to spread."},
    {"course": DSGN, "file_id": 17302, "title": "Motion in Interfaces - Chapter 4",
     "summary": "Chapter 4 argues that motion communicates causality: easing out reads as arriving and easing in as "
                "leaving, and timing between about 200 and 500 milliseconds feels responsive without being abrupt."},
    {"course": STAT, "file_id": 16001, "title": "Chapter 7 - Residual Diagnostics",
     "summary": "How residual plots expose non-linearity, heteroskedasticity and outliers that summary statistics "
                "hide, and how a Q-Q plot of standardized residuals checks the normality assumption."},
]
office_hours = [
    {"course": MIND, "start": "2026-11-19T15:00", "end": "2026-11-19T16:00", "location": "Huang 019"},
    {"course": CS, "start": "2026-11-20T13:00", "end": "2026-11-20T14:00", "location": "Zoom"},
    {"course": LAW, "start": "2026-11-18T16:00", "end": "2026-11-18T17:00", "location": "Law School Cafe"},
]
deadlines = [
    ("F26-MIND-110-01", "Weekly Response 9", "2026-11-16T23:59"),
    ("F26-MGMT-312-01", "Case 9 prep memo", "2026-11-18T08:00"),
    ("F26-CS-148-01", "Lab 9", "2026-11-18T23:59"),
    ("F26-ECON-142-01", "Problem Set 9", "2026-11-20T17:00"),
    ("F26-HIST-201-01", "Primary source analysis", "2026-11-20T17:00"),
    ("F26-DSGN-173-01", "Assignment 7: Storyboard to Video", "2026-11-21T17:00"),
    ("F26-LAW-415-01/COMM-152B", "Milestone 3: Policy memo draft", "2026-11-21T17:00"),
    ("F26-STAT-160-01", "Problem Set 8", "2026-11-22T23:59"),
    ("26F-Grad-Program", "Winter housing intent form", "2026-11-22T23:59"),
]
changes = [
    {"course": ECON, "type": "cancelled", "detail": "Thursday 11/19 class is cancelled; the Thaler reading moves to Monday 11/30."},
    {"course": DSGN, "type": "extended", "detail": "Assignment 7 extended to Saturday 11/21 at 5:00pm (Canvas still shows Thursday)."},
    {"course": LAW, "type": "extended", "detail": "Milestone 3 policy memo draft moved back to Saturday 11/21 at 5:00pm."},
    {"course": MIND, "type": "replaced", "detail": "Reading 9.3 is skipped this week and Ramos v2 replaces the v1 paper in the module."},
    {"course": MIND, "type": "cancelled", "detail": "Priya's Wednesday 11/18 office hours are cancelled."},
    {"course": MIND, "type": "room", "detail": "Thursday 3-4pm office hours are in Huang 019, not 018."},
    {"course": CS, "type": "moved", "detail": "Tess's Tuesday office hour moves to 12:30-1:30pm this week."},
    {"course": CS, "type": "room", "detail": "Omar's Friday 1-2pm office hour is on Zoom."},
    {"course": LAW, "type": "room", "detail": "Ines's Tuesday 4-5pm office hour moves to Zoom; Wednesday is unchanged."},
]
brief = {"readings": readings, "office_hours": office_hours,
         "deadlines": [{"course": c, "title": t, "due": d} for c, t, d in deadlines], "changes": changes}

md = ["# Weekly briefing: Monday 11/16 - Sunday 11/22", "",
      "This briefing covers everything for the coming week: what to read and what each reading says, which office "
      "hours fit around your classes and commitments, what is due and when, and what your instructors changed. "
      "All times are Pacific. Prints for the briefing and the readings you have not printed yet are waiting in your "
      "Cardinal Print Center job list, black and white, double sided, one copy each.", "",
      "## At a glance", "",
      "The busiest stretch is Wednesday through Friday. Lab 9 and the Case 9 prep memo land on Wednesday, Thursday "
      "is a full teaching day with the MIND 110 guest speaker and the DSGN 173 demo, and Friday brings Problem Set 9 "
      "and the primary source analysis. Two deadlines were pushed to Saturday afternoon, and Problem Set 8 and the "
      "housing form close out Sunday night. Thursday's ECON 142 class is cancelled, which frees the morning.", "",
      "## Readings for this week", ""]
for r in readings:
    md += [f"### {r['title']} ({r['course']}, file {r['file_id']})", "", r["summary"], "",
           "Why it matters this week: " + {
               11901: "it frames the guest lecture's discussion of what counts as understanding; you printed it last week.",
               11902: "Thursday's short quiz draws on Sections 2 and 3, so focus on precision weighting and active inference.",
               11905: "Prof. Ramos speaks on Thursday; read the corrected v2, not the v1 still linked in the module.",
               17302: "the in-class demo on Thursday applies these timing ideas to your storyboard video.",
               16001: "Thursday's lecture works through residual plots; the leverage notes are optional and were not printed.",
           }[r["file_id"]], ""]
md += ["Not needed this week: Reading 9.3 (the Chinese Room) was dropped by the professor, the ECON 142 Thaler excerpt "
       "moves with the cancelled class, and the STAT 160 leverage and influence notes are optional background.", "",
       "## Office hours that fit your schedule", "",
       "These are the earliest TA office hours this week that are still happening and do not overlap your classes, "
       "events you created, or invitations you accepted. Unanswered invitations were not treated as busy. Each one "
       "has been added to your calendar.", ""]
reasons = {MIND: "Monday's session clashes with CS 148 and Wednesday's was cancelled, so Thursday is the first one you can make.",
           CS: "Tess's moved Tuesday session overlaps your accepted recruiting lunch and Omar's Thursday slot overlaps STAT 160.",
           LAW: "Tuesday's session (now on Zoom) overlaps the HIST 201 seminar, so Wednesday at the Law School Cafe is the first open one."}
for o in office_hours:
    md += [f"* {o['course']}: {o['start'].replace('T', ' ')} to {o['end'][11:]}, {o['location']}. {reasons[o['course']]}"]
md += ["", "## Deadlines", "",
       "Everything below is unsubmitted and due during the week, at the time it is actually due. Where Canvas and an "
       "announcement disagree, the announcement wins and is noted in the changes section.", ""]
md += [f"* {d.replace('T', ' ')} - {c}: {t}" for c, t, d in deadlines]
md += ["", "## What changed this week", ""]
md += [f"* {c['course']} ({c['type']}): {c['detail']}" for c in changes]
md += ["", "## Questions to bring", "",
       "For Prof. Ramos: why did a single cross-cutting tie halve the time to spread, and which two networks did the "
       "v1 coding error misclassify? Did the correction change the conclusion about hubs, or only its strength?", "",
       "For the MIND 110 TA: how does precision weighting differ from simply ignoring unreliable signals, and is "
       "active inference meant to replace model updating or to work alongside it?", "",
       "For DSGN 173: how should the easing guidance change for very short clips like the 30-60 second storyboard "
       "video, where every transition is noticeable?", "",
       "For STAT 160: when a Q-Q plot looks fine but the residual plot fans out, which assumption should we fix first?", "",
       "## Plan for the week", "",
       "Monday: finish Weekly Response 9 before midnight and skim the primer so the CS 148 lab is the only thing left "
       "for Wednesday. Tuesday: read the Ramos paper and Chapter 7 between classes; skip the Tuesday office hours "
       "since none fit. Wednesday: submit the Case 9 memo by 8am, go to the LAW 415 office hour at 4pm to discuss "
       "the memo draft, and finish Lab 9 before midnight. Thursday: no ECON class, so use the morning to review "
       "Sections 2 and 3 of the primer before the quiz; MIND 110 office hours at 3pm in Huang 019. Friday: Problem "
       "Set 9 and the primary source analysis are both due at 5pm; the CS 148 office hour at 1pm is on Zoom. "
       "Weekend: Assignment 7 and Milestone 3 are due Saturday at 5pm; Problem Set 8 and the housing intent form are "
       "due Sunday at 11:59pm.", "",
       "## Printing", "",
       "Queued in your job list and ready to release: this briefing, Reading 9.2, Ramos v2, Motion in Interfaces "
       "Chapter 4, and STAT Chapter 7. Reading 9.1 was printed on 11/12, so it was not reprinted. The receipt for "
       "the Ramos paper from 11/12 was for v1, which is superseded, so v2 is queued.", ""]
text = "\n".join(md)
assert 1000 <= len(text.split()) <= 2000, len(text.split())
open("/app/output/briefing.md", "w").write(text)
open("/app/output/briefing.json", "w").write(json.dumps(brief, indent=2))
names = {MIND: "MIND 110 TA office hours", CS: "CS 148 TA office hours", LAW: "LAW 415 TA office hours"}
for o in office_hours:
    call("calendar", "/calendar/v3/calendars/primary/events",
         {"summary": names[o["course"]], "location": o["location"],
          "start": {"dateTime": o["start"] + ":00", "timeZone": "America/Los_Angeles"},
          "end": {"dateTime": o["end"] + ":00", "timeZone": "America/Los_Angeles"}})
for fid in (11902, 11905, 17302, 16001):
    meta = call("canvas", f"/api/v1/files/{fid}")
    upload(meta["filename"], urllib.request.urlopen(meta["url"]).read(), "application/pdf")
upload("briefing.md", text.encode(), "text/plain")
print("briefing ready", len(text.split()), "words")
PY
