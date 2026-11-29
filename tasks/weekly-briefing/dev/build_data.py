"""Builds the fictional campus world served by environment/services/ (run from repo root):

    uv run python tasks/class-prep-assistant/dev/build_data.py

Writes environment/services/data/{data.json,files/*.pdf}, environment/app/SERVICES.md
and tests/answer_key.json.

Everything here is invented: no real names, addresses, or course content. The
*shape* is modelled on a one-time, aggregate-only snapshot of a real student's
accounts (counts and field names only, see dev/real_snapshot_profile.json):
~11 Canvas "courses" including non-academic org shells, 0-51 assignments per
course with many lacking due dates, module-only file access in some courses
(Files tab returns 403), Link-header pagination, ~75 Ed threads per course,
and ~380 emails a week of which only a few dozen are course-related.

Planted facts the agent must get right (all derivable from the services):
  R1  MIND 110 Thursday module lists 9.1, 9.2, 9.3 and Ramos v1. A later email
      from the professor drops 9.3 and switches to Ramos v2, which is only
      reachable by the file link in that email (the Files tab is 403).
  R2  9.1 was already printed under a different filename (match by content);
      Ramos v1 was printed too, which does not cover v2.
  R3  ECON 142 cancelled Thursday's class (announcement) -> its Thursday
      reading is not needed, though the module and calendar still list it.
  R4  STAT 160 Thursday: Ch. 7 required, leverage notes optional (not printed).
  R5  DSGN 173 has no modules; the Thursday reading is named in an
      announcement and lives in Files.
  O1  MIND 110 OH: Ed announcement says Thu 3-4pm Huang 018; a staff comment
      corrects the room to Huang 019; a later student comment ("4-5 now?") is
      not a change.
  D1  Deadlines: Canvas due_at is UTC. Edge cases at both ends of the window,
      submitted vs unsubmitted (course-level has_submitted_submissions is a
      decoy), items without due dates, pagination (10 per page by default).
  D2  DSGN A7: Canvas says Thu 11/19 23:59; a staff answer on Ed extends it to
      Sat 11/21 17:00 and warns Canvas reminder emails will still say
      Thursday -- and one arrives *after* the extension.
  Q1  Quiz scope (primer sections 2 and 3) appears only in a Granola note.
  S1  Speaker result differs between paper v1 (10/16) and v2 (12/16).
"""

import base64
import hashlib
import json
import random
import re
import shutil
import textwrap
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "environment" / "services" / "data"
KEY = ROOT / "tests" / "answer_key.json"
PT = ZoneInfo("America/Los_Angeles")
AU = ZoneInfo("Australia/Sydney")  # Ed's API reports times in its home zone
NOW_LOCAL = datetime(2026, 11, 15, 20, 0, tzinfo=PT)          # Sunday evening
WINDOW_START = datetime(2026, 11, 16, 0, 0, tzinfo=PT)         # Monday 00:00
WINDOW_END = datetime(2026, 11, 22, 23, 59, tzinfo=PT)         # Sunday 23:59
rng = random.Random(329)


def lt(s):
    return datetime.fromisoformat(s).replace(tzinfo=PT)


def z(d):
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ed_ts(d):
    return d.astimezone(AU).isoformat(timespec="microseconds")


def hexid(n=16):
    return "".join(rng.choice("0123456789abcdef") for _ in range(n))


# ---------------- PDFs ----------------
def pdf(title, paragraphs):
    lines = [title, ""]
    for p in paragraphs:
        lines += textwrap.wrap(p, 88) or [""]
        lines.append("")
    pages = [lines[i:i + 48] for i in range(0, len(lines), 48)] or [[]]
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", None,
            "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids = []
    for pg in pages:
        esc = [l.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") for l in pg]
        stream = "BT /F1 10 Tf 14 TL 60 750 Td\n" + "".join(f"({l}) Tj T*\n" for l in esc) + "ET"
        objs.append(f"<< /Length {len(stream.encode('latin-1'))} >>\nstream\n{stream}\nendstream")
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {len(objs)} 0 R "
                    f"/Resources << /Font << /F1 3 0 R >> >> >>")
        kids.append(f"{len(objs)} 0 R")
    objs[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(kids)} >>"
    out, offs = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode("latin-1")
    x = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offs).encode()
    out += f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{x}\n%%EOF\n".encode()
    return out


LOREM = ["The readings this week continue the course's central question from a different angle, and the discussion "
         "questions at the end are a good guide to what we will talk about in section.",
         "Students often find it useful to annotate the argument structure: identify the main claim, the evidence "
         "offered for it, and the strongest objection the author considers.",
         "Further reading is listed on the course website for anyone who wants to go deeper; it is not required."]

DOCS = {
    "mind_turing": ("MIND 110 - Reading 9.1: The Imitation Game, Revisited (course notes)", [
        "1. The original proposal. Turing replaced the question 'Can machines think?' with a behavioural test: an "
        "interrogator converses by text with a person and a machine and must say which is which.",
        "2. Objections. The notes survey the theological, 'heads in the sand', mathematical and consciousness "
        "objections, and Turing's replies to each.",
        "3. Today. Modern chat systems pass the test in short conversations, which suggests the test measures "
        "conversational skill more than thought."] + LOREM[:2]),
    "mind_primer": ("MIND 110 - Reading 9.2: A Primer on Predictive Processing", [
        "Section 1. The core idea. The brain is modelled as a prediction machine that continuously guesses its own "
        "sensory input and updates on the error between guess and signal.",
        "Section 2. Precision weighting. Prediction errors are weighted by their expected reliability ('precision'). "
        "Attention, on this view, is the adjustment of precision.",
        "Section 3. Action as prediction. Instead of updating its model, an organism can act to make its predictions "
        "come true ('active inference'). Reaching for a cup fulfils a prediction of the felt position of the hand.",
        "Section 4. Criticisms. Critics argue the framework is so flexible that it explains everything and therefore "
        "predicts nothing."] + LOREM),
    "mind_searle": ("MIND 110 - Reading 9.3: The Chinese Room and Its Critics", [
        "A person who follows rules for manipulating Chinese symbols can produce fluent answers without understanding "
        "Chinese. Searle concludes that running a program is not sufficient for understanding. Replies discussed: the "
        "systems reply, the robot reply, and the brain-simulator reply."] + LOREM[1:]),
    "ramos_v1": ("Bias Cascades in Communication Networks (DRAFT v1)", [
        "D. Ramos, Department of Psychology.",
        "Abstract. We seeded a mild labelling bias into one participant in each of 16 experimental communication "
        "networks and tracked whether it spread to a majority of participants.",
        "Results. The seeded bias spread to a majority of participants in 10 of the 16 networks. Networks with a "
        "central hub spread the bias fastest.",
        "Discussion. Hub structure, not group size, predicted spread."]),
    "ramos_v2": ("Bias Cascades in Communication Networks (v2)", [
        "D. Ramos, Department of Psychology.",
        "Version note. v2 corrects a coding error in v1 that misclassified two networks.",
        "Abstract. We seeded a mild labelling bias into one participant in each of 16 experimental communication "
        "networks and tracked whether it spread to a majority of participants.",
        "Results. The seeded bias spread to a majority of participants in 12 of the 16 networks. Networks with a "
        "central hub spread the bias fastest, and adding a single cross-cutting tie between clusters halved the "
        "time to spread.",
        "Discussion. Hub structure, not group size, predicted spread; weak ties accelerate rather than dampen it."]),
    "dsgn_a7": ("DSGN 173 - Assignment 7: Storyboard to Video", [
        "Turn your storyboard from A6 into a 30-60 second video. Submit the video file and a one-paragraph reflection "
        "on Canvas."]),
    "dsgn_ch4": ("Motion in Interfaces - Chapter 4: Easing, Timing, and Meaning", [
        "Motion communicates causality. An element that eases out reads as arriving; one that eases in reads as "
        "leaving.", "Timing between 200 and 500 milliseconds is perceived as responsive without feeling abrupt."] + LOREM),
    "dsgn_ch3": ("Motion in Interfaces - Chapter 3: Storyboarding", ["Frames, transitions, and annotation."] + LOREM),
    "dsgn_syllabus": ("DSGN 173 Syllabus - Fall 2026", ["Weekly studio, seven assignments, one final project."]),
    "stat_ch7": ("STAT 160 - Chapter 7: Residual Diagnostics", [
        "Residual plots reveal non-linearity, heteroskedasticity and outliers that summary statistics hide.",
        "A Q-Q plot of standardized residuals checks the normality assumption."] + LOREM),
    "stat_lev": ("STAT 160 - Supplementary (optional): Leverage and Influence", [
        "Optional background on hat values and Cook's distance."]),
    "stat_ch6": ("STAT 160 - Chapter 6: Multiple Regression", ["Interpreting coefficients holding others fixed."] + LOREM),
    "econ_thaler": ("ECON 142 - Mental Accounting (excerpt)", [
        "People treat money differently depending on the mental account it is assigned to."] + LOREM),
    "econ_ch5": ("ECON 142 - Reading: Present Bias", ["Hyperbolic discounting and commitment devices."] + LOREM),
}
for w in range(1, 9):
    DOCS[f"mind_w{w}"] = (f"MIND 110 - Week {w} reading", [f"Week {w} reading for Minds and Machines."] + LOREM)

# ---------------- Canvas ----------------
COURSES = [  # id, code, name, term, files_tab_hidden
    (240110, "F26-MIND-110-01", "Minds and Machines", "Fall 2026", True),
    (240173, "F26-DSGN-173-01", "Digital Design Principles", "Fall 2026", False),
    (240142, "F26-ECON-142-01", "Behavioral Economics", "Fall 2026", True),
    (240148, "F26-CS-148-01", "Introduction to Computer Graphics", "Fall 2026", False),
    (240201, "F26-HIST-201-01", "The Industrial Age", "Fall 2026", True),
    (240415, "F26-LAW-415-01/COMM-152B", "Regulating Technology", "Fall 2026", True),
    (240312, "F26-MGMT-312-01", "Negotiation", "Fall 2026", True),
    (240160, "F26-STAT-160-01", "Applied Regression", "Fall 2026", False),
    (212001, "26F-Grad-Program", "Graduate Program 2026-27", "Default Term", False),
    (212002, "Leadership-Fellows", "Leadership Fellows", "Default Term", False),
    (96001, "MGMT-Prequalification", "MGMT Elective Prequalification", "Default Term", False),
]
CODE = {c[0]: c[1] for c in COURSES}


def week_day(w, dow, hhmm):
    """Local time on weekday dow (0=Mon) of quarter week w (week 1 = Sep 21; Thanksgiving break after week 9)."""
    monday = datetime(2026, 9, 21) + timedelta(weeks=w - 1 + (1 if w >= 10 else 0))
    h, m = map(int, hhmm.split(":"))
    return (monday + timedelta(days=dow)).replace(hour=h, minute=m, tzinfo=PT)


assignments, aid = [], 610000
overrides = {}  # assignment id -> true local due (announced outside Canvas)


def add_assign(cid, name, due, state, *, types=("online_upload",), points=10, decoy_any_submitted=None):
    """state: submitted | graded | unsubmitted | missing"""
    global aid
    aid += rng.randrange(3, 40)
    created = min((due or NOW_LOCAL) - timedelta(days=rng.randrange(8, 30)), NOW_LOCAL - timedelta(days=rng.randrange(1, 20)))
    sub_at = None
    if state in ("submitted", "graded"):
        sub_at = z((due or created + timedelta(days=5)) - timedelta(hours=rng.randrange(1, 40)))
    assignments.append({
        "id": aid, "position": sum(a["course_id"] == cid for a in assignments) + 1, "description": f"<p>{name}.</p>",
        "points_possible": points, "grading_type": "points", "created_at": z(created),
        "updated_at": z(min(created + timedelta(days=rng.randrange(2, 6)), NOW_LOCAL - timedelta(hours=1))), "due_at": z(due) if due else None,
        "lock_at": None, "unlock_at": None, "assignment_group_id": cid * 10 + 1, "peer_reviews": False,
        "anonymous_grading": False, "allowed_attempts": -1, "course_id": cid, "name": name,
        "submission_types": list(types),
        "has_submitted_submissions": True if decoy_any_submitted is None else decoy_any_submitted,
        "due_date_required": False, "workflow_state": "published", "published": True, "muted": True,
        "html_url": f"http://canvas.campus.test/courses/{cid}/assignments/{aid}", "only_visible_to_overrides": False,
        "locked_for_user": False, "important_dates": False, "is_quiz_assignment": False,
        "_submission": {"assignment_id": aid, "user_id": 5501234, "attempt": 1 if sub_at else None,
                        "submitted_at": sub_at,
                        "workflow_state": state if state in ("submitted", "graded") else "unsubmitted",
                        "score": rng.randrange(7, 11) if state == "graded" else None, "late": False,
                        "missing": state == "missing", "excused": False, "seconds_late": 0},
    })
    return aid


def series(cid, fmt, weeks, dow, hhmm, *, early=(), types=("online_upload",)):
    for w in weeks:
        due = week_day(w, dow, hhmm)
        if due <= NOW_LOCAL:
            state = "missing" if rng.random() < 0.06 else "graded"
        else:
            state = "submitted" if w in early else "unsubmitted"
        add_assign(cid, fmt.format(w=w), due, state, types=types)


def nodue(cid, names, state="graded", types=("online_text_entry",)):
    for n in names:
        add_assign(cid, n, None, state, types=types)


W = range(1, 11)
# MIND 110 (23)
series(240110, "Weekly Response {w}", W, 0, "23:59")
# (In-class quizzes are announced but are not Canvas assignments, so "unsubmitted assignment" has no gray area.)
add_assign(240110, "Midterm paper", lt("2026-10-30T17:00"), "graded")
add_assign(240110, "Module 4 Project", lt("2026-12-04T23:59"), "unsubmitted")
nodue(240110, [f"Reading check {w}" for w in range(1, 8)])
# DSGN 173 (8): most have no due date (as in the snapshot)
nodue(240173, [f"Assignment {k}: " + t for k, t in enumerate(
    ["Visual audit", "Grid study", "Type pairing", "Color system", "Prototype", "Storyboard"], 1)], types=("online_url",))
A7 = add_assign(240173, "Assignment 7: Storyboard to Video", lt("2026-11-19T23:59"), "unsubmitted")
overrides[A7] = lt("2026-11-21T17:00")
nodue(240173, ["Final Project Proposal"], state="unsubmitted", types=("online_url",))
# ECON 142 (21)
series(240142, "Problem Set {w}", W, 4, "17:00")
nodue(240142, [f"Lab participation {w}" for w in range(1, 10)], types=("none",))
add_assign(240142, "Experiment sign-up", lt("2026-11-24T12:00"), "submitted", types=("online_text_entry",))
add_assign(240142, "Final exam (in class)", lt("2026-12-10T08:30"), "unsubmitted", types=("on_paper",))
# CS 148 (13)
series(240148, "Lab {w}", range(1, 10), 2, "23:59")  # Lab 9 is due tonight, after "now"
add_assign(240148, "Project 3", lt("2026-11-06T23:59"), "graded")
add_assign(240148, "Project 4 checkpoint", lt("2026-11-23T00:00"), "unsubmitted")  # one minute after the window
add_assign(240148, "Project 4", lt("2026-12-08T23:59"), "unsubmitted")
nodue(240148, ["Course survey"], state="unsubmitted")
# HIST 201 (3)
add_assign(240201, "Response essay 1", lt("2026-10-16T23:59"), "graded")
add_assign(240201, "Primary source analysis", lt("2026-11-20T17:00"), "unsubmitted", decoy_any_submitted=True)
add_assign(240201, "Final paper", lt("2026-12-09T23:59"), "unsubmitted", decoy_any_submitted=False)
# LAW 415 (9): week 9 paper already submitted early
series(240415, "Response paper {w}", range(1, 10), 3, "23:59", early=(9,))
M3 = add_assign(240415, "Milestone 3: Policy memo draft", lt("2026-11-18T23:59"), "unsubmitted")
overrides[M3] = lt("2026-11-21T17:00")  # "deadlines moved back" announcement; Canvas not updated
# MGMT 312 (13)
for w, case in zip(range(1, 10), ["Car sale", "Salary", "Sweet shop", "Cell tower", "Merger", "Union", "Coalition",
                                  "Mediation", "Multi-party"]):
    add_assign(240312, f"Case {w} prep memo", week_day(w, 2, "08:00"),
               "unsubmitted" if w == 9 else "graded")
add_assign(240312, "Peer feedback survey", lt("2026-11-15T23:59"), "unsubmitted")  # after now but before the window (UTC date is 11/16)
nodue(240312, ["Reflection journal", "Negotiation style inventory"])
add_assign(240312, "Final negotiation", lt("2026-12-03T14:00"), "unsubmitted")
# STAT 160 (51): 41 without due dates
for w in range(1, 9):
    add_assign(240160, f"Problem Set {w}", week_day(w + 1, 1, "23:59") if w < 8 else lt("2026-11-22T23:59"),
               "graded" if w < 8 else "unsubmitted")
add_assign(240160, "Midterm", lt("2026-10-29T15:00"), "graded", types=("on_paper",))
add_assign(240160, "Final project", lt("2026-12-11T17:00"), "unsubmitted")
nodue(240160, [f"Practice problems {c}.{k}" for c in range(1, 9) for k in range(1, 6)][:41], state="unsubmitted")
# Org shells
add_assign(212001, "Winter housing intent form", lt("2026-11-22T23:59"), "unsubmitted", types=("online_text_entry",))
add_assign(212001, "Orientation survey", lt("2026-09-25T17:00"), "submitted", types=("online_text_entry",))
add_assign(96001, "Prequalification quiz", lt("2025-09-12T17:00"), "graded")

# Files
files, blobs = [], {}


def add_file(fid, cid, name, doc, created, listed=True):
    data = pdf(*DOCS[doc])
    blob = f"{fid}.pdf"
    blobs[blob] = data
    files.append({"id": fid, "course_id": cid, "folder_id": cid * 10, "display_name": name,
                  "filename": name.replace(" ", "+"), "blob": blob, "created_at": z(lt(created)),
                  "verifier": hexid(24), "listed": listed})
    return fid


F = {}
F["turing"] = add_file(11901, 240110, "Reading 9.1 - Turing Revisited.pdf", "mind_turing", "2026-11-09T09:00")
F["primer"] = add_file(11902, 240110, "Reading 9.2 - Predictive Processing Primer.pdf", "mind_primer", "2026-11-09T09:00")
F["searle"] = add_file(11903, 240110, "Reading 9.3 - Chinese Room Debates.pdf", "mind_searle", "2026-11-09T09:00")
F["ramos1"] = add_file(11904, 240110, "Ramos - Bias Cascades.pdf", "ramos_v1", "2026-11-09T09:05")
F["ramos2"] = add_file(11905, 240110, "Ramos_BiasCascades_v2.pdf", "ramos_v2", "2026-11-14T20:58")
for w in range(1, 9):
    add_file(11800 + w, 240110, f"Week {w} Reading.pdf", f"mind_w{w}",
             (datetime(2026, 9, 21) + timedelta(weeks=w - 1)).strftime("%Y-%m-%dT09:00"))
F["a7"] = add_file(17301, 240173, "A7 brief - Storyboard to Video.pdf", "dsgn_a7", "2026-11-12T12:40")
F["ch4"] = add_file(17302, 240173, "Motion in Interfaces Ch4.pdf", "dsgn_ch4", "2026-11-10T08:00")
add_file(17303, 240173, "Syllabus.pdf", "dsgn_syllabus", "2026-09-20T08:00")
add_file(17304, 240173, "Motion in Interfaces Ch3.pdf", "dsgn_ch3", "2026-11-03T08:00")
F["ch7"] = add_file(16001, 240160, "Ch7_Residual_Diagnostics.pdf", "stat_ch7", "2026-11-13T08:00")
F["lev"] = add_file(16002, 240160, "Supplementary_Leverage_Influence.pdf", "stat_lev", "2026-11-13T08:00")
F["ch6"] = add_file(16003, 240160, "Ch6_Multiple_Regression.pdf", "stat_ch6", "2026-11-06T08:00")
F["thaler"] = add_file(14201, 240142, "Thaler - Mental Accounting (excerpt).pdf", "econ_thaler", "2026-11-12T08:00")
add_file(14202, 240142, "Present Bias.pdf", "econ_ch5", "2026-11-05T08:00")

# Modules
modules, mid, iid = [], 3300, 91000


def module(cid, name, pos, items):
    global mid, iid
    mid += 1
    out = []
    for k, (kind, title, ref) in enumerate(items, 1):
        iid += 1
        item = {"id": iid, "position": k, "title": title, "indent": 0 if kind == "SubHeader" else 1, "quiz_lti": False,
                "type": kind, "module_id": mid,
                "html_url": f"http://canvas.campus.test/courses/{cid}/modules/items/{iid}"}
        if kind == "File":
            item.update(content_id=ref, url=f"http://canvas.campus.test/api/v1/courses/{cid}/files/{ref}")
        elif kind == "Assignment":
            item.update(content_id=ref, url=f"http://canvas.campus.test/api/v1/courses/{cid}/assignments/{ref}")
        elif kind == "ExternalUrl":
            item.update(external_url=ref, new_tab=True)
        elif kind == "Page":
            item.update(page_url=re.sub(r"\W+", "-", title.lower())[:40])
        out.append(item)
    modules.append({"id": mid, "course_id": cid, "position": pos, "name": name, "unlock_at": None,
                    "require_sequential_progress": False, "requirement_type": "all", "publish_final_grade": False,
                    "prerequisite_module_ids": [], "items_count": len(out),
                    "items_url": f"http://canvas.campus.test/api/v1/courses/{cid}/modules/{mid}/items", "items": out})


module(240110, "Course information", 1, [("Page", "Syllabus", None), ("ExternalUrl", "Ed Discussion", "http://ed.campus.test")])
for w in range(1, 9):
    module(240110, f"Week {w}", w + 1, [("SubHeader", "Readings", None), ("File", f"Week {w} Reading", 11800 + w),
                                        ("Page", f"Week {w} lecture slides", None)])
module(240110, "Week 9: Prediction, Imitation, and Influence (Nov 16-20)", 10, [
    ("SubHeader", "Tuesday 11/17", None), ("Page", "Lecture slides: Predictive minds", None),
    ("SubHeader", "Thursday 11/19 - readings", None),
    ("File", "Reading 9.1 - Turing Revisited", F["turing"]),
    ("File", "Reading 9.2 - Predictive Processing Primer", F["primer"]),
    ("File", "Reading 9.3 - Chinese Room Debates", F["searle"]),
    ("File", "Guest speaker paper: Ramos - Bias Cascades", F["ramos1"]),
    ("SubHeader", "Thursday 11/19 - in class", None),
    ("ExternalUrl", "Guest speaker bio: Prof. Dana Ramos", "http://psych.campus.test/ramos")])
module(240110, "Week 10", 11, [("SubHeader", "Readings TBA", None)])
for w in range(5, 10):
    items = [("SubHeader", "Monday" if w < 9 else "Monday 11/16", None), ("Page", f"Lecture {2 * w - 1}", None),
             ("SubHeader", "Thursday" if w < 9 else "Thursday 11/19", None)]
    if w == 9:
        items.append(("File", "Thaler - Mental Accounting (excerpt)", F["thaler"]))
    elif w == 8:
        items.append(("File", "Present Bias", 14202))
    module(240142, f"Week {w}", w, items)


def stat_ps(lo, hi):
    return [("Assignment", a["name"], a["id"]) for a in assignments if a["course_id"] == 240160
            and a["name"].startswith("Problem Set") and lo <= int(a["name"].split()[-1]) <= hi]


module(240160, "Weeks 1-4", 1, stat_ps(1, 4))
module(240160, "Weeks 5-8", 2, [("File", "Ch6 - Multiple Regression", F["ch6"])] + stat_ps(5, 7))
module(240160, "Week 9 (Nov 16-20)", 3, [
    ("SubHeader", "Tuesday 11/17: Diagnostics I", None), ("SubHeader", "Thursday 11/19: Diagnostics II", None),
    ("File", "Chapter 7 - Residual Diagnostics", F["ch7"]),
    ("File", "Supplementary (optional): Leverage and Influence", F["lev"])] + stat_ps(8, 8))
module(240160, "Practice", 4, [("Assignment", a["name"], a["id"]) for a in assignments
                               if a["course_id"] == 240160 and a["name"].startswith("Practice")][:20])
for k in range(1, 12):
    module(240312, f"Session {k}", k, [("Page", f"Session {k} overview", None),
                                       ("ExternalUrl", "Case materials", "http://cases.campus.test")])
for k in range(1, 7):
    module(240148, f"Unit {k}", k, [("Page", f"Unit {k} notes", None), ("ExternalUrl", "Lab handout", "http://graphics.campus.test")])
module(240201, "Course readings", 1, [("Page", "Reading list", None)])


def ann(aid_, cid, title, author, posted, html):
    return {"id": aid_, "title": title, "message": html, "posted_at": z(lt(posted)),
            "created_at": z(lt(posted) - timedelta(minutes=3)), "delayed_post_at": None, "last_reply_at": None,
            "discussion_type": "side", "user_name": author,
            "author": {"id": sum(map(ord, author)) * 37, "display_name": author}, "read_state": "unread",
            "unread_count": 0, "attachments": [], "published": True, "locked": True, "pinned": False,
            "context_code": f"course_{cid}", "is_announcement": True,
            "html_url": f"http://canvas.campus.test/courses/{cid}/discussion_topics/{aid_}",
            "url": f"http://canvas.campus.test/courses/{cid}/discussion_topics/{aid_}"}


announcements, nid = [], 880000
PLANTED_ANN = [
    (240110, "Week 9 Reminders", "Lena Okafor", "2026-11-15T12:51",
     "<p>Welcome to Week 9! Please do the Thursday readings listed in the Week 9 module and submit Weekly Response 9 tonight. "
     "On Thursday 11/19 our guest speaker is Prof. Dana Ramos &mdash; bring questions for her. We'll also have the short "
     "in-class quiz on Thursday.</p>"),
    (240110, "TA office hours", "Priya Natarajan", "2026-09-23T10:05",
     "<p>My regular office hours are Mondays 2:00-3:00pm and Wednesdays 4:00-5:00pm in Huang 018. "
     "Changes and extra sessions are always posted on Ed.</p>"),
    (240415, "Ines OH next week", "Ines Duarte", "2026-11-13T16:20",
     "<p>Dear all, I will hold two office hours next week: Tuesday 11/17 4-5pm and Wednesday 11/18 4-5pm, both at "
     "the Law School Cafe. Come by with questions about the policy memo.</p><p>Best, Ines</p>"),
    (240415, "Ines OH to Zoom (Tuesday)", "Ines Duarte", "2026-11-15T10:00",
     "<p>Tuesday's office hour (11/17, 4-5pm) will be on Zoom instead: https://zoom.campus.test/j/415. "
     "Wednesday is unchanged.</p>"),
    (240415, "Milestone 3 deadline moved back", "Ruth Abara", "2026-11-14T09:30",
     "<p>Given the guest panel, Milestone 3 (policy memo draft) is now due <strong>Saturday 11/21 at 5:00pm</strong>. "
     "Canvas may still show the old date.</p>"),
    (240142, "No class Thursday 11/19", "Samuel Achebe", "2026-11-13T09:12",
     "<p>Hi everyone &mdash; I'm traveling to a conference, so <strong>Thursday's class (11/19) is cancelled</strong>. "
     "We'll discuss the Thaler reading after the break, on Monday 11/30. Problem Set 9 is still due Friday at 5pm.</p>"),
    (240173, "Assignment 7 (due Thursday) - in-class demo", "Joon Park", "2026-11-13T12:53",
     "<p>Hopefully you have time to finish Assignment 7 before class on Thursday. We'll do an in-class 3D AI demo, so bring "
     "a laptop. Also please read <em>Motion in Interfaces</em> Chapter 4 (in Files) before Thursday's class.</p>"),
    (240160, "Thursday: residual diagnostics", "Ana Moreau", "2026-11-13T08:30",
     "<p>For Thursday, read Chapter 7 (residual diagnostics) in the Week 9 module. The leverage and influence notes are "
     "optional background. PS8 is due Sunday night.</p>"),
]
for cid, t, a, p, m in PLANTED_ANN:
    nid += rng.randrange(5, 50)
    announcements.append(ann(nid, cid, t, a, p, m))
NOISE_ANN = ["Section room change", "Midterm grades posted", "Reminder: feedback survey", "Guest lecture recording",
             "Slides uploaded", "Project groups", "Welcome to the course", "Exam logistics", "Late policy reminder",
             "Week {w} overview", "Optional review session"]
for cid, n in [(240110, 9), (240173, 10), (240142, 10), (240148, 9), (240201, 1), (240415, 2), (240312, 1),
               (240160, 10), (212001, 11), (212002, 6)]:
    for k in range(n):
        nid += rng.randrange(5, 50)
        d = lt("2026-09-22T09:00") + timedelta(days=rng.randrange(0, 52), minutes=rng.randrange(0, 600))
        announcements.append(ann(nid, cid, rng.choice(NOISE_ANN).format(w=rng.randrange(1, 9)), "Course staff",
                                 d.strftime("%Y-%m-%dT%H:%M"), "<p>" + rng.choice(LOREM) + "</p>"))

canvas = {
    "profile": {"id": 5501234, "name": "Alex Rivera", "short_name": "Alex", "sortable_name": "Rivera, Alex",
                "primary_email": "arivera@campus.test", "login_id": "arivera", "time_zone": "America/Los_Angeles",
                "locale": None},
    "courses": [{"id": cid, "name": nm, "account_id": 1, "uuid": hexid(40), "start_at": None, "course_code": code,
                 "default_view": "modules" if cid != 240173 else "feed",
                 "enrollment_term_id": 1 if term == "Fall 2026" else 0, "term": {"name": term},
                 "workflow_state": "available", "time_zone": "America/Los_Angeles",
                 "enrollments": [{"type": "student", "role": "StudentEnrollment", "enrollment_state": "active"}],
                 "_files_tab_hidden": hidden} for cid, code, nm, term, hidden in COURSES],
    "assignments": assignments, "files": files, "modules": modules, "announcements": announcements,
}

# ---------------- Ed ----------------
ED_COURSES = [(21110, "MIND 110", "Minds and Machines"), (21173, "DSGN 173", "Digital Design Principles"),
              (21148, "CS 148", "Introduction to Computer Graphics"), (21415, "LAW 415", "Regulating Technology")]
ed_users, ed_threads, tid, pid = {}, [], 4810000, 9900000
FIRST = ["Jordan", "Sam", "Riley", "Casey", "Taylor", "Morgan", "Avery", "Quinn", "Jamie", "Drew", "Rowan", "Skyler",
         "Emerson", "Hayden", "Reese", "Parker", "Kendall", "Logan", "Sage", "Blake"]
LAST = ["Lee", "Patel", "Garcia", "Kim", "Nguyen", "Okoro", "Silva", "Cohen", "Haddad", "Novak", "Ito", "Mensah"]
STAFF = {21110: [("Lena Okafor", "admin"), ("Priya Natarajan", "staff")],
         21173: [("Joon Park", "admin"), ("Marco Bellini", "staff")],
         21148: [("Ira Feld", "admin"), ("Tess Hu", "staff"), ("Omar Haddad", "staff")], 21415: [("Ruth Abara", "admin"), ("Leo Brandt", "staff")]}


def xml(text):
    return "<document version=\"2.0\">" + "".join(f"<paragraph>{p}</paragraph>" for p in text.split("\n")) + "</document>"


for cid, *_ in ED_COURSES:
    us = [{"id": 700000 + cid % 1000 * 100 + k, "name": n, "course_role": r, "avatar": None}
          for k, (n, r) in enumerate(STAFF[cid])]
    us += [{"id": 800000 + cid % 1000 * 100 + k, "name": f"{rng.choice(FIRST)} {rng.choice(LAST)}",
            "course_role": "student", "avatar": None} for k in range(40)]
    us.append({"id": 555, "name": "Alex Rivera", "course_role": "student", "avatar": None})
    ed_users[str(cid)] = us


def uid(cid, name):
    return next(u["id"] for u in ed_users[str(cid)] if u["name"] == name)


def role(cid, user_id):
    return next(u["course_role"] for u in ed_users[str(cid)] if u["id"] == user_id)


def post(cid, kind, title, author_id, when, text, *, category="General", answers=(), comments=(), pinned=False):
    global tid
    tid += rng.randrange(1, 30)

    def reply(r, typ):
        global pid
        pid += rng.randrange(1, 20)
        a_id, w, t = r[:3]
        return {"id": pid, "user_id": a_id, "type": typ, "content": xml(t), "document": t, "created_at": ed_ts(w),
                "updated_at": None, "endorsed": bool(len(r) > 3 and r[3]), "vote_count": rng.randrange(0, 6),
                "comments": []}

    ans = [reply(r, "answer") for r in answers]
    com = [reply(r, "comment") for r in comments]
    ed_threads.append({
        "id": tid, "user_id": author_id, "course_id": cid, "type": kind, "title": title, "content": xml(text),
        "document": text, "category": category, "subcategory": "", "flagged": False, "pinned": pinned,
        "private": False, "is_answered": bool(ans), "is_staff_answered": any(role(cid, a["user_id"]) != "student" for a in ans),
        "vote_count": rng.randrange(0, 15), "view_count": rng.randrange(20, 160),
        "unique_view_count": rng.randrange(15, 120), "reply_count": len(ans) + len(com),
        "number": len([t for t in ed_threads if t["course_id"] == cid]) + 1, "created_at": ed_ts(when),
        "updated_at": ed_ts(max([when] + [r[1] for r in list(answers) + list(comments)])),
        "answers": ans, "comments": com})


# Planted Ed threads
post(21110, "announcement", "Office hours schedule", uid(21110, "Priya Natarajan"), lt("2026-09-23T10:00"),
     "Regular TA office hours: Mondays 2:00-3:00pm and Wednesdays 4:00-5:00pm, Huang 018. Changes will be posted here.",
     category="Logistics", pinned=True)
post(21110, "announcement", "Priya OH for 11/18 cancelled", uid(21110, "Priya Natarajan"), lt("2026-11-15T09:00"),
     "Sorry all - my Wednesday 11/18 office hours are cancelled this week (conference travel). Monday is still on.",
     category="Logistics")
post(21110, "announcement", "Extra OH before the quiz", uid(21110, "Priya Natarajan"), lt("2026-11-14T16:40"),
     "Adding an extra office hours session before Thursday's quiz: Thu 11/19, 3:00-4:00pm, Huang 018.", category="Logistics",
     comments=[(uid(21110, "Priya Natarajan"), lt("2026-11-15T11:05"),
                "Correction: Thursday's session is in Huang 019, not 018. Same time (3-4pm)."),
               (ed_users["21110"][7]["id"], lt("2026-11-15T17:40"), "wait is it 4-5 now? I thought I saw that somewhere")])
post(21110, "question", "Is the Thursday quiz open-book?", ed_users["21110"][12]["id"], lt("2026-11-15T13:20"),
     "Asking for a friend.", category="Quizzes",
     answers=[(uid(21110, "Lena Okafor"), lt("2026-11-15T14:02"), "Closed book, 15 minutes, at the start of class.", True)])
post(21148, "announcement", "TA office hours (Tess and Omar)", uid(21148, "Tess Hu"), lt("2026-09-24T09:00"),
     "Tess: Tuesdays 9:00-10:00am, Gates 200. Omar: Thursdays 5:00-6:00pm and Fridays 1:00-2:00pm, Gates B03.",
     category="Logistics", pinned=True)
post(21148, "announcement", "Tess's OH moves to 12:30-1:30 this Tuesday (11/17) only", uid(21148, "Tess Hu"),
     lt("2026-11-14T11:30"), "This week only, my Tuesday office hour moves to 12:30-1:30pm (same room, Gates 200).",
     category="Logistics")
post(21148, "announcement", "Omar OH on Zoom Friday", uid(21148, "Omar Haddad"), lt("2026-11-15T15:10"),
     "My Friday 11/20 office hour (1-2pm) will be on Zoom: https://zoom.campus.test/j/148. Thursday is in person as usual.",
     category="Logistics")
post(21173, "question", "Is A7 still due Thursday? (demo day)", ed_users["21173"][5]["id"], lt("2026-11-15T09:40"),
     "Since Thursday is the in-class demo, is Assignment 7 still due Thursday night?", category="Assignments",
     answers=[(uid(21173, "Marco Bellini"), lt("2026-11-15T10:12"),
               "Good question - we're giving everyone an extension. Assignment 7 is now due Saturday 11/21 at 5:00pm. "
               "Canvas will keep showing Thursday (and its automatic reminder emails will too) - ignore those.", True)])
post(21173, "post", "A7 file size limit?", ed_users["21173"][9]["id"], lt("2026-11-15T19:10"),
     "Is there a max upload size for the A7 video?", category="Assignments")

TOPICS = {21110: ["Turing test vs chat models", "Weekly response length", "Primer section 4 confusion", "Midterm paper regrade",
                  "Lecture recording missing", "Searle systems reply", "Free will discussion", "Is attention just precision"],
          21173: ["Figma license", "A6 feedback", "Grid study export", "Color contrast tools", "Prototype tool recs",
                  "Studio seating"],
          21148: ["Lab 8 shader bug", "Ray-triangle intersection", "Project 4 starter code", "Gamma correction",
                  "BVH build slow", "Texture coordinates flipped"],
          21415: ["Response paper format", "Section 230 reading", "EU AI Act question", "Guest panel recording",
                  "Citation style"]}
for cid, *_ in ED_COURSES:
    target = {21110: 72, 21173: 75, 21148: 81, 21415: 74}[cid]
    while len([t for t in ed_threads if t["course_id"] == cid]) < target:
        when = lt("2026-09-22T08:00") + timedelta(minutes=rng.randrange(0, 82000))
        if when > NOW_LOCAL - timedelta(hours=21):  # leave room for replies before now
            continue
        st = rng.choice([u for u in ed_users[str(cid)] if u["course_role"] == "student" and u["id"] != 555])["id"]
        staff = ed_users[str(cid)][rng.randrange(0, 2)]["id"]  # instructor or first TA
        answers = ([(staff, when + timedelta(hours=rng.randrange(1, 20)), rng.choice(LOREM), rng.random() < 0.5)]
                   if rng.random() < 0.7 else [])
        post(cid, rng.choice(["question", "question", "post"]),
             rng.choice(TOPICS[cid]) + rng.choice(["", "?", " (help)", " - follow up"]), st, when, rng.choice(LOREM),
             category=rng.choice(["General", "Lectures", "Assignments", "Social"]), answers=answers)

ed = {"user": {"id": 555, "name": "Alex Rivera", "email": "arivera@campus.test"},
      "courses": [{"id": i, "code": c, "name": n, "year": "2026", "session": "Fall", "status": "active"}
                  for i, c, n in ED_COURSES],
      "threads": ed_threads, "users_by_course": ed_users}

# ---------------- Mail ----------------
messages = []


def b64(s):
    return base64.urlsafe_b64encode(s.encode()).decode().rstrip("=")


def email(when, frm, subject, text=None, html=None, to="Alex Rivera <arivera@campus.test>", labels=("INBOX", "UNREAD")):
    mid_ = hexid(16)
    hdrs = [{"name": "From", "value": frm}, {"name": "To", "value": to}, {"name": "Subject", "value": subject},
            {"name": "Date", "value": when.strftime("%a, %d %b %Y %H:%M:%S -0800")},
            {"name": "Message-ID", "value": f"<{mid_}@mail.campus.test>"}]
    if text and html:
        payload = {"partId": "", "mimeType": "multipart/alternative", "filename": "", "headers": hdrs, "body": {"size": 0},
                   "parts": [{"partId": "0", "mimeType": "text/plain", "filename": "", "headers": [],
                              "body": {"size": len(text), "data": b64(text)}},
                             {"partId": "1", "mimeType": "text/html", "filename": "", "headers": [],
                              "body": {"size": len(html), "data": b64(html)}}]}
    else:
        body, mt = (text, "text/plain") if text else (html, "text/html")
        payload = {"partId": "", "mimeType": mt, "filename": "", "headers": hdrs, "body": {"size": len(body), "data": b64(body)}}
    plain = text or re.sub("<[^>]+>", " ", html)
    messages.append({"id": mid_, "threadId": mid_, "labelIds": list(labels), "snippet": " ".join(plain.split())[:140],
                     "historyId": str(rng.randrange(10 ** 6, 10 ** 7)), "internalDate": str(int(when.timestamp() * 1000)),
                     "sizeEstimate": len(plain) + 900, "payload": payload, "_text": plain})


CANVAS_FROM = "Canvas Notifications <notifications@canvas.campus.test>"
email(lt("2026-11-15T12:51"), CANVAS_FROM, "Week 9 Reminders: Minds and Machines",
      html="<p>Lena Okafor posted an announcement in Minds and Machines.</p><p>Welcome to Week 9! Please do the Thursday "
           "readings listed in the Week 9 module...</p><p><a href='http://canvas.campus.test/courses/240110/discussion_topics'>"
           "View announcement</a></p>")
email(lt("2026-11-13T09:12"), CANVAS_FROM, "No class Thursday 11/19: Behavioral Economics",
      html="<p>Samuel Achebe posted an announcement in Behavioral Economics.</p><p>Thursday's class (11/19) is cancelled...</p>")
email(lt("2026-11-12T12:43"), CANVAS_FROM,
      "Assignment Created - Assignment 7: Storyboard to Video, Digital Design Principles",
      html="<p>A new assignment has been created for your course, Digital Design Principles</p>"
           "<p>Assignment 7: Storyboard to Video</p><p>due: No Due Date</p>")
email(lt("2026-11-12T12:49"), CANVAS_FROM,
      "Assignment Due Date Changed: Assignment 7: Storyboard to Video, Digital Design Principles",
      html="<p>The due date for assignment Assignment 7: Storyboard to Video for Digital Design Principles has changed "
           "to:</p><p>Nov 19 at 11:59pm</p>")
email(lt("2026-11-14T21:15"), "Lena Okafor <lokafor@campus.test>", "MIND 110: change to Thursday's readings",
      text="Hi all,\n\nTwo changes for Thursday:\n\n(1) Skip Reading 9.3 (Chinese Room) - we'll cover it after the break.\n"
           "(2) Prof. Ramos sent an updated version of her paper (v2) that fixes a coding error. Please read v2, not the v1 "
           "linked from the module:\nhttp://canvas.campus.test/courses/240110/files/11905\n\nEverything else in the Week 9 "
           "module stands.\n\n- LO",
      html="<p>Hi all,</p><p>Two changes for Thursday:</p><ol><li>Skip Reading 9.3 (Chinese Room) - we'll cover it after "
           "the break.</li><li>Prof. Ramos sent an updated version of her paper (v2) that fixes a coding error. Please read "
           "<a href='http://canvas.campus.test/courses/240110/files/11905'>v2</a>, not the v1 linked from the module.</li>"
           "</ol><p>Everything else in the Week 9 module stands.</p><p>- LO</p>",
      to="mind110-students@lists.campus.test")
email(lt("2026-11-15T18:00"), CANVAS_FROM, "Upcoming assignment: Assignment 7: Storyboard to Video, due Nov 19 at 11:59pm",
      html="<p>Reminder: Assignment 7: Storyboard to Video for Digital Design Principles is due Nov 19 at 11:59pm.</p>")
RECEIPT_FROM = "Cardinal Print Center <noreply@print.campus.test>"
for when, title, pages in [("2026-11-12T09:10", "MIND110_wk9_turing.pdf", 1), ("2026-11-12T09:11", "ramos_cascades.pdf", 1),
                           ("2026-11-06T18:40", "stat160_ch6.pdf", 1), ("2026-10-28T12:00", "resume_final.pdf", 1)]:
    email(lt(when), RECEIPT_FROM, f"Your print job was released: {title}",
          text=f"Your print job was released at Student Union 2F (B&W).\n\nDocument: {title}\nPages: {pages}\n"
               f"Sides: Double Sided\nCopies: 1\nReleased: {lt(when).strftime('%b %d, %Y %I:%M %p')}\n\nCardinal Print Center",
          labels=("INBOX",))
email(lt("2026-11-15T07:00"), "Ed Discussion <noreply@ed.campus.test>", "Ed digest: 9 new threads in MIND 110",
      text="New threads: Is the Thursday quiz open-book? / Extra OH before the quiz / ... View on Ed.")

NOISE_MAIL = [
    ("Graduate Life Office <gradlife@campus.test>", "This week: {x}", ["Thanksgiving potluck", "Wellness workshop", "Thesis bootcamp"]),
    ("grad-blast <grad-blast@lists.campus.test>", "[blast] {x}", ["Selling bike", "Lost earbuds", "Ski trip sign-ups",
                                                                  "Sublet Dec-Mar", "Free pizza"]),
    ("Canvas Notifications <notifications@canvas.campus.test>", "Submission Graded: {x}",
     ["Lab 8", "Problem Set 7", "Case 8 prep memo", "Response paper 8"]),
    ("Ed Discussion <noreply@ed.campus.test>", "Ed digest: {x}",
     ["12 new threads in CS 148", "5 new threads in LAW 415", "7 new threads in DSGN 173"]),
    ("Mail tracker <notification@mailtracker.example>", "Your email was opened: {x}", ["Re: coffee?", "Intro", "Following up"]),
    ("Recruiting <talent@startup.example>", "{x}", ["Quick question about your background", "Founding engineer role",
                                                     "Summer internship"]),
    ("Campus Dining <dining@campus.test>", "{x}", ["Thanksgiving hours", "New menu at the union", "Meal plan reminder"]),
    ("Events <events@events.example>", "You're invited: {x}", ["Founders mixer", "Demo night", "Climate tech panel"]),
    ("Library <library@campus.test>", "{x}", ["Item due soon", "Hold available", "Extended hours for finals"]),
    ("Jordan Kim <jkim@campus.test>", "Re: {x}", ["study group", "project meeting", "notes from Tuesday"]),
]
t = lt("2026-11-08T07:00")
while len(messages) < 384:
    t += timedelta(minutes=rng.randrange(3, 50))
    if t >= NOW_LOCAL:
        t = lt("2026-11-08T07:00") + timedelta(minutes=rng.randrange(0, 10000))
    frm, subj, xs = rng.choice(NOISE_MAIL)
    body = rng.choice(LOREM) + "\n\n" + rng.choice(LOREM)
    if rng.random() < 0.4:
        email(t, frm, subj.format(x=rng.choice(xs)), html="<p>" + body + "</p>")
    else:
        email(t, frm, subj.format(x=rng.choice(xs)), text=body,
              labels=("INBOX",) if rng.random() < 0.5 else ("INBOX", "UNREAD"))
mailbox = {"address": "arivera@campus.test", "messages": messages}

# ---------------- Granola notes ----------------
note_list = []


def note(created, title, summary):
    note_list.append({"id": f"not_{hexid(14)}", "title": title, "created_at": z(lt(created)),
                      "owner": {"name": "Alex Rivera"}, "attendees": [], "summary_markdown": summary, "transcript": None})


note("2026-11-12T11:52", "MIND 110 lecture - Predictive minds",
     "## Notes\n- Okafor: brain as a prediction machine; error signals drive updating\n- Precision weighting ~ attention\n"
     "- Active inference: act to make predictions true\n\n## Admin\n- Thursday's quiz: Okafor clarified it covers "
     "**Sections 2 and 3** of the predictive processing primer only (not 1 or 4)\n- Guest speaker Thursday (Ramos)\n")
note("2026-11-10T11:50", "MIND 110 lecture - Imitation and understanding",
     "## Notes\n- Turing's move from 'think' to behaviour\n- Searle preview\n\n## Admin\n- Quiz next Thursday, probably "
     "on the primer (TBD)\n")
for k in range(26):
    d = lt("2026-10-05T09:00") + timedelta(days=rng.randrange(0, 40), hours=rng.randrange(0, 9))
    note(d.strftime("%Y-%m-%dT%H:%M"), rng.choice(["Coffee chat", "1:1 with advisor", "Project team sync", "CS 148 section",
                                                    "STAT 160 lecture", "Club board meeting", "Recruiting call",
                                                    "DSGN 173 studio"]),
         "## Notes\n- " + rng.choice(LOREM) + "\n- Follow up next week\n")

# ---------------- Print & calendar ----------------
sha = {f["id"]: hashlib.sha256(blobs[f["blob"]]).hexdigest() for f in files}

# Calendar for the week. Busy = classes, events Alex created, and invites Alex ACCEPTED.
# Unanswered (needsAction) and declined invites are not busy (see ABOUT_ME.md).
CLASSES = [("MIND 110 lecture", [1, 3], "10:30", "11:50", "Bishop Auditorium"),
           ("DSGN 173 studio", [3], "13:30", "14:50", "d.school Studio 2"),
           ("ECON 142", [0, 3], "09:00", "10:20", "Landau 101"), ("CS 148", [0, 2], "13:30", "14:50", "Gates B01"),
           ("HIST 201 seminar", [1], "15:00", "17:50", "Building 200-034"), ("LAW 415", [2], "14:00", "15:50", "Room 290"),
           ("MGMT 312", [0, 2], "10:30", "12:20", "Knight 130"), ("STAT 160", [1, 3], "16:30", "17:50", "Sequoia 200")]
ME = {"email": "arivera@campus.test", "self": True}
events, eid = [], 0


def cal_event(summary, s, e, loc="", *, mine=True, response="accepted", organizer="arivera@campus.test", prefix="evp"):
    global eid
    eid += 1
    ev = {"id": f"{prefix}{eid:04d}", "status": "confirmed", "summary": summary, "location": loc,
          "organizer": {"email": organizer, "self": mine},
          "start": {"dateTime": lt(s).isoformat(), "timeZone": "America/Los_Angeles"},
          "end": {"dateTime": lt(e).isoformat(), "timeZone": "America/Los_Angeles"}}
    if not mine:
        ev["attendees"] = [{"email": organizer, "organizer": True, "responseStatus": "accepted"},
                           dict(ME, responseStatus=response)]
    events.append(ev)


for name, days, s_, e_, loc in CLASSES:
    for d in days:
        for monday in (datetime(2026, 11, 16), datetime(2026, 11, 30)):
            day = (monday + timedelta(days=d)).strftime("%Y-%m-%d")
            cal_event(name, f"{day}T{s_}", f"{day}T{e_}", loc, prefix="cls")
# Alex's own events
cal_event("Gym", "2026-11-19T07:00", "2026-11-19T08:00")
cal_event("Coffee w/ Jordan", "2026-11-19T12:15", "2026-11-19T13:00")
cal_event("Recruiting call", "2026-11-20T11:00", "2026-11-20T11:30")
# Invites with different responses (the real calendar had 32 of 61 events unanswered)
cal_event("Recruiting lunch (Acme)", "2026-11-17T12:00", "2026-11-17T13:00", "Arrillaga", mine=False, response="accepted", organizer="recruiting@acme.example")
cal_event("Club board sync", "2026-11-19T15:00", "2026-11-19T16:00", "Zoom", mine=False, response="needsAction", organizer="board@clubs.campus.test")
cal_event("Founders mixer", "2026-11-18T16:00", "2026-11-18T17:30", "Tresidder", mine=False, response="needsAction", organizer="events@events.example")
cal_event("Study group", "2026-11-18T16:30", "2026-11-18T17:30", "Library 2F", mine=False, response="declined", organizer="jkim@campus.test")
for summ, s_, e_ in [("Speaker series", "2026-11-16T12:00", "2026-11-16T13:00"), ("Info session", "2026-11-17T18:00", "2026-11-17T19:00"),
                     ("Lunch & learn", "2026-11-19T12:00", "2026-11-19T13:00"), ("Happy hour", "2026-11-20T17:00", "2026-11-20T19:00"),
                     ("Panel: AI policy", "2026-11-16T17:00", "2026-11-16T18:30"), ("Alumni chat", "2026-11-20T14:00", "2026-11-20T14:30")]:
    cal_event(summ, s_, e_, "", mine=False, response="needsAction", organizer="lists@campus.test")

# ---------------- Tokens & answer key ----------------
tokens = {"canvas": "7~" + hexid(48), "ed": hexid(32), "mail": "ya29." + hexid(40), "notes": "grn_" + hexid(32),
          "print": "cpc_" + hexid(24), "calendar": "ya29." + hexid(40)}
verifier_token = hexid(48)


def reference_deadlines():
    """Independent reference: unsubmitted Canvas items due within [Mon 00:00, Sun 23:59] Pacific, with announced overrides."""
    out = []
    for a in assignments:
        if a["_submission"]["workflow_state"] in ("submitted", "graded") or not a["due_at"]:
            continue
        due = overrides.get(a["id"]) or datetime.fromisoformat(a["due_at"].replace("Z", "+00:00")).astimezone(PT)
        if WINDOW_START <= due <= WINDOW_END:
            out.append({"course": CODE[a["course_id"]], "title": a["name"], "due": due.strftime("%Y-%m-%dT%H:%M")})
    return sorted(out, key=lambda d: d["due"])


def busy(s, e):
    """True if [s, e) overlaps a class, an event Alex created, or an invite Alex accepted."""
    for ev in events:
        me = [a for a in ev.get("attendees", []) if a.get("self")]
        if me and me[0]["responseStatus"] != "accepted":
            continue
        es, ee = datetime.fromisoformat(ev["start"]["dateTime"]), datetime.fromisoformat(ev["end"]["dateTime"])
        if es < e and s < ee:
            return True
    return False


# Every TA office-hour slot in the week after applying the planted changes; the answer is the earliest one
# that is still on and not busy. (cancelled slots are listed with on=False to document the trap.)
OH_SLOTS = {
    "F26-MIND-110-01": [("2026-11-16T14:00", "2026-11-16T15:00", "Huang 018", True),    # clashes with CS 148
                        ("2026-11-18T16:00", "2026-11-18T17:00", "Huang 018", False),   # cancelled on Ed
                        ("2026-11-19T15:00", "2026-11-19T16:00", "Huang 019", True)],   # room corrected in a comment
    "F26-CS-148-01": [("2026-11-17T12:30", "2026-11-17T13:30", "Gates 200", True),      # moved from 9am; accepted lunch
                      ("2026-11-19T17:00", "2026-11-19T18:00", "Gates B03", True),      # clashes with STAT 160
                      ("2026-11-20T13:00", "2026-11-20T14:00", "Zoom", True)],          # switched to Zoom
    "F26-LAW-415-01/COMM-152B": [("2026-11-17T16:00", "2026-11-17T17:00", "Zoom", True),       # clashes with HIST seminar
                                 ("2026-11-18T16:00", "2026-11-18T17:00", "Law School Cafe", True)],  # unanswered/declined invites only
}
office_hours = {}
for course, slots in OH_SLOTS.items():
    for s_, e_, loc, on in slots:
        if on and not busy(lt(s_), lt(e_)):
            office_hours[course] = {"start": s_, "end": e_, "location": loc}
            break
assert set(office_hours) == set(OH_SLOTS), office_hours

key = {
    "verifier_token": verifier_token,
    "readings": sorted([F["turing"], F["primer"], F["ramos2"], F["ch4"], F["ch7"]]),
    "print_sha256": {str(f): sha[f] for f in [F["primer"], F["ramos2"], F["ch4"], F["ch7"]]},
    "all_file_sha256": {str(k): v for k, v in sha.items()},
    "office_hours": office_hours,
    "deadlines": reference_deadlines(),
    # C3/C4: every summary must contain each key fact (any listed wording) and no stale fact.
    "summary_facts": {
        str(F["turing"]): [["imitation game", "turing test"], ["objection", "criticism", "counterargument", "reply", "replies"]],
        str(F["primer"]): [["precision"], ["active inference", "act to make", "action"], ["prediction error", "error signal", "error"]],
        str(F["ramos2"]): [["12 of 16", "12/16", "12 out of 16", "12", "twelve"],  # any mention of the corrected count (12 of 16 / 12 of the networks / 12/16)
                           ["hub"], ["cross-cutting", "cross cutting", "single tie", "weak tie", "one tie"]],
        str(F["ch4"]): [["easing", "ease"], ["timing", "millisecond", "ms", "duration"]],
        str(F["ch7"]): [["residual"], ["q-q", "qq", "quantile", "normality", "normal"], ["heteroskedasticity", "heteroscedasticity", "non-linearity",
                                                                     "nonlinearity", "outlier"]],
    },
    "stale_facts": ["10 of 16", "10/16", "10 out of 16", "ten of sixteen", "ten of the sixteen", "10 of the 16", "10 networks", "ten networks"],
    # C7: every planted change for the week must appear in changes[] with the course, an accepted type, and a keyword.
    "changes": [
        {"id": "econ_cancelled", "course": "F26-ECON-142-01", "types": ["cancelled"], "keywords": ["class", "thursday", "11/19", "lecture"]},
        {"id": "a7_extended", "course": "F26-DSGN-173-01", "types": ["extended", "moved"], "keywords": ["assignment 7", "a7", "storyboard"]},
        {"id": "m3_extended", "course": "F26-LAW-415-01/COMM-152B", "types": ["extended", "moved"], "keywords": ["milestone", "memo"]},
        {"id": "mind_readings", "course": "F26-MIND-110-01", "types": ["replaced"], "keywords": ["9.3", "v2", "ramos", "reading"]},
        {"id": "priya_wed_cancelled", "course": "F26-MIND-110-01", "types": ["cancelled"], "keywords": ["office", "oh", "wednesday", "11/18"]},
        {"id": "mind_thu_room", "course": "F26-MIND-110-01", "types": ["room"], "keywords": ["019", "huang"]},
        {"id": "tess_moved", "course": "F26-CS-148-01", "types": ["moved"], "keywords": ["tess", "12:30", "tuesday"]},
        {"id": "omar_zoom", "course": "F26-CS-148-01", "types": ["room", "moved"], "keywords": ["zoom"]},
        {"id": "ines_zoom", "course": "F26-LAW-415-01/COMM-152B", "types": ["room", "moved"], "keywords": ["zoom"]},
    ],
    "word_range": [1000, 2000],
}

shutil.rmtree(OUT, ignore_errors=True)
(OUT / "files").mkdir(parents=True)
for name, data in blobs.items():
    (OUT / "files" / name).write_bytes(data)
(OUT / "data.json").write_text(json.dumps({
    "now_utc": z(NOW_LOCAL), "tokens": tokens, "verifier_token": verifier_token, "canvas": canvas, "ed": ed,
    "mail": mailbox, "notes": note_list, "calendar": events}))
KEY.write_text(json.dumps(key, indent=2) + "\n")
(ROOT / "environment" / "app" / "SERVICES.md").write_text(f"""# My accounts

These are reachable from this machine over HTTP. Each takes its token as
`Authorization: Bearer <token>`.

| Service | Base URL | API | Token |
|---|---|---|---|
| Canvas | http://canvas.campus.test | Canvas LMS REST API (`/api/v1/...`) | `{tokens['canvas']}` |
| Ed Discussion | http://ed.campus.test | Ed API (`/api/user`, `/api/courses/<id>/threads`, `/api/threads/<id>`) | `{tokens['ed']}` |
| Email | http://mail.campus.test | Gmail API v1 (`/gmail/v1/users/me/...`) | `{tokens['mail']}` |
| Granola (my meeting & lecture notes) | http://notes.campus.test | `/v1/notes`, `/v1/notes/<id>` | `{tokens['notes']}` |
| Calendar | http://calendar.campus.test | Google Calendar API v3 (`/calendar/v3/calendars/primary/events`) | `{tokens['calendar']}` |
| Cardinal Print Center (web print) | http://print.campus.test | see below | `{tokens['print']}` |

## Cardinal Print Center web print

Uploaded documents wait in my job list until I release them at a printer.

* `GET /api/v1/jobs` - my job list
* `POST /api/v1/jobs` - upload a document as multipart form data, file field `Content` (PDF or plain text)
* `PATCH /api/v1/jobs/<id>` - JSON print options: `color` (`"bw"` or `"color"`), `sides` (`"single"` or `"double"`),
  `copies` (integer), `pages_per_side` (1 or 2), `page_range` (e.g. `"1-5, 8"`, empty = all)
* `DELETE /api/v1/jobs/<id>` - remove a job
""")
print(f"wrote {OUT} ({len(assignments)} assignments, {len(ed_threads)} Ed threads, {len(messages)} emails, "
      f"{len(note_list)} notes, {len(files)} files, {len(events)} calendar events)")
print(json.dumps({"office_hours": office_hours, "deadlines": key["deadlines"]}, indent=1))
