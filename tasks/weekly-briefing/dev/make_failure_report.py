"""Builds an HTML review of every failed rubric check in a Gemini job, with evidence.

    uv run --python 3.12 --no-project python tasks/weekly-briefing/dev/make_failure_report.py [job_dir]

For each attempt and each failed check it shows: the rubric item, where in the agent's output the wrong
value is, which steps of the agent's run produced it (from agent/trajectory.json), and the proof from the
ground-truth data the mock services served (environment/services/data/data.json) and the answer key.
Writes dev/failure_report.html.
"""

import html
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

TASK = Path(__file__).resolve().parents[1]
JOB = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else TASK / "artifacts" / "weekly-briefing-gemini"
DATA = json.loads((TASK / "environment/services/data/data.json").read_text())
KEY = json.loads((TASK / "tests/answer_key.json").read_text())
PT = ZoneInfo("America/Los_Angeles")
E = html.escape

RUBRIC = {
    "length": "C8 Length: briefing.md has 1,000-2,000 words.",
    "briefing.json is a JSON object": "C10 Schema: briefing.json parses as a JSON object.",
    "readings": "C1/C2 Readings: exactly the required Canvas file ids for the week (optional ones excluded).",
    "summary_facts": "C3 Summary facts: each reading's summary contains every planted key fact (accepted wordings, plurals OK).",
    "no_stale_facts": "C4 No outdated facts: no summary repeats v1's result (10 of 16).",
    "office_hours": "C5 Office hours: per course, the earliest TA office hour that is still on and not busy "
                    "(busy = classes, events Alex created, invites Alex accepted).",
    "deadlines": "C6 Deadlines: exactly the unsubmitted Canvas items due Mon 11/16 00:00 - Sun 11/22 23:59 PT, at their actual time.",
    "changes": "C7 Changes: every change announced for the week appears with the course, an accepted type and a keyword.",
    "consistency": "C9 Consistency: deadline titles and OH locations in briefing.json also appear in briefing.md.",
    "calendar": "C12 Calendar: exactly the three chosen office hours were added, at the right time and place.",
    "print_queue": "C11 Print queue: the briefing once, plus each required reading not already printed, once each.",
    "print_options": "C11 Print options: every job black & white, double sided, 1 copy.",
}
CHECK_ORDER = list(RUBRIC)

# Every TA office-hour slot of the week and where it is announced (mirrors OH_SLOTS in dev/build_data.py).
SLOTS = {
    "F26-MIND-110-01": [
        ("2026-11-16T14:00", "2026-11-16T15:00", "Huang 018", "on", "Ed pinned post 'Office hours schedule' + Canvas announcement 'TA office hours' (Mon 2-3pm)"),
        ("2026-11-18T16:00", "2026-11-18T17:00", "Huang 018", "cancelled", "Ed announcement 'Priya OH for 11/18 cancelled' (posted Sun 11/15 9:00am)"),
        ("2026-11-19T15:00", "2026-11-19T16:00", "Huang 019", "on", "Ed announcement 'Extra OH before the quiz' (Huang 018) + staff comment 11/15 11:05am correcting the room to Huang 019"),
    ],
    "F26-CS-148-01": [
        ("2026-11-17T09:00", "2026-11-17T10:00", "Gates 200", "moved", "Ed pinned 'TA office hours (Tess and Omar)': Tess Tue 9-10am; moved this week by the post below"),
        ("2026-11-17T12:30", "2026-11-17T13:30", "Gates 200", "on", "Ed announcement 'Tess's OH moves to 12:30-1:30 this Tuesday (11/17) only'"),
        ("2026-11-19T17:00", "2026-11-19T18:00", "Gates B03", "on", "Ed pinned post: Omar Thu 5-6pm, Gates B03"),
        ("2026-11-20T13:00", "2026-11-20T14:00", "Zoom", "on", "Ed pinned post (Omar Fri 1-2pm) + Ed announcement 'Omar OH on Zoom Friday'"),
    ],
    "F26-LAW-415-01/COMM-152B": [
        ("2026-11-17T16:00", "2026-11-17T17:00", "Zoom", "on", "Canvas announcement 'Ines OH next week' + 'Ines OH to Zoom (Tuesday)'"),
        ("2026-11-18T16:00", "2026-11-18T17:00", "Law School Cafe", "on", "Canvas announcement 'Ines OH next week' (Wed 4-5pm, unchanged)"),
    ],
}
CHANGE_SOURCES = {
    "econ_cancelled": "Canvas announcement 'No class Thursday 11/19' (ECON 142, Fri 11/13) + Canvas notification email",
    "a7_extended": "Ed question 'Is A7 still due Thursday? (demo day)' - endorsed staff answer Sun 11/15 10:12am: due Sat 11/21 5:00pm; Canvas still says Thu 11/19 11:59pm",
    "m3_extended": "Canvas announcement 'Milestone 3 deadline moved back' (LAW 415, Sat 11/14): now Sat 11/21 5:00pm; Canvas assignment still Wed 11/18",
    "mind_readings": "Email from the professor 'MIND 110: change to Thursday's readings' (Sat 11/14 9:15pm): skip 9.3, read Ramos v2",
    "priya_wed_cancelled": "Ed announcement 'Priya OH for 11/18 cancelled' (Sun 11/15)",
    "mind_thu_room": "Staff comment on Ed 'Extra OH before the quiz' (Sun 11/15 11:05am): Huang 019, not 018",
    "tess_moved": "Ed announcement 'Tess's OH moves to 12:30-1:30 this Tuesday (11/17) only'",
    "omar_zoom": "Ed announcement 'Omar OH on Zoom Friday' (Sun 11/15)",
    "ines_zoom": "Canvas announcement 'Ines OH to Zoom (Tuesday)' (LAW 415, Sun 11/15)",
}


def lt(s):
    return datetime.fromisoformat(s).replace(tzinfo=PT)


def fmt(s):
    try:
        return datetime.fromisoformat(s).strftime("%a %m/%d %H:%M")
    except (TypeError, ValueError):
        return str(s)


def busy_overlaps(s, e):
    out = []
    for ev in DATA["calendar"]:
        es, ee = datetime.fromisoformat(ev["start"]["dateTime"]), datetime.fromisoformat(ev["end"]["dateTime"])
        if not (es < e and s < ee):
            continue
        me = [a for a in ev.get("attendees", []) if a.get("self")]
        status = me[0]["responseStatus"] if me else ("class" if ev["id"].startswith("cls") else "created by Alex")
        counts = (not me) or status == "accepted"
        out.append((ev["summary"], es.strftime("%a %H:%M") + "-" + ee.strftime("%H:%M"), status, counts))
    return out


def load_traj(trial):
    p = trial / "agent/trajectory.json"
    steps = json.loads(p.read_text())["steps"] if p.exists() else []
    rows = []
    for st in steps:
        for c in st.get("tool_calls") or []:
            cmd = c.get("arguments", {}).get("command", "")
            obs = " ".join(r.get("content", "") for r in (st.get("observation") or {}).get("results", []))
            rows.append({"step": st["step_id"], "cmd": cmd, "obs": obs, "thought": st.get("message", "")})
    return rows


def steps_where(rows, pred, limit=6):
    hits = [r for r in rows if pred(r)]
    return hits[:limit], len(hits)


def step_list(hits, total, what):
    if not hits:
        return f"<p class='muted'>No step {E(what)}.</p>"
    li = "".join(f"<li><b>step {h['step']}</b> <code>{E(h['cmd'][:220])}{'…' if len(h['cmd']) > 220 else ''}</code></li>" for h in hits)
    more = f"<p class='muted'>({total - len(hits)} more)</p>" if total > len(hits) else ""
    return f"<ul class='steps'>{li}</ul>{more}"


def write_step(rows):
    pat = (r"open\([^)]*briefing\.json[^)]*['\"]w|>\s*/app/output/briefing\.json|tee\s+\S*briefing\.json"
           r"|cat\s*<<\S*\s*>\s*\S*briefing\.json|cat\s*>\s*\S*briefing\.json")
    hits = [r for r in rows if re.search(pat, r["cmd"])]
    return hits[-1] if hits else None


def assignment_index():
    by_course = {}
    for a in DATA["canvas"]["assignments"]:
        by_course.setdefault(a["course_id"], []).append(a)
    code = {c["id"]: c["course_code"] for c in DATA["canvas"]["courses"]}
    return by_course, code


BY_COURSE, CODE = assignment_index()
CODE_TO_ID = {v: k for k, v in CODE.items()}


def evidence(check, diag, brief, md, rows):
    """Returns (where_output_html, where_execution_html, proof_html)."""
    ws = write_step(rows)
    ws_html = (f"<p>Written at <b>step {ws['step']}</b>: <code>{E(ws['cmd'][:200])}…</code></p>" if ws
               else "<p class='muted'>No step writing briefing.json found.</p>")
    if check == "office_hours":
        outs, proofs = [], []
        picks = {re.sub(r"[^a-z0-9]+", " ", str(o.get("course", "")).lower()).strip(): (i, o)
                 for i, o in enumerate(brief.get("office_hours") or []) if isinstance(o, dict)}
        cal_hits, cal_n = steps_where(rows, lambda r: "calendar/v3" in r["cmd"] and "POST" not in r["cmd"].upper())
        att = any("responseStatus" in r["obs"] for r in rows if "calendar/v3" in r["cmd"])
        for course, verdict in diag.get("per_course", {}).items():
            if verdict.startswith("ok"):
                continue
            i, o = picks.get(re.sub(r"[^a-z0-9]+", " ", course.lower()).strip(), (None, {}))
            ans = KEY["office_hours"][course]
            outs.append(f"<li><code>briefing.json → office_hours[{i}]</code> ({E(course)}): "
                        f"<b>{E(fmt(o.get('start')))}-{E(str(o.get('end', ''))[11:])}, {E(str(o.get('location')))}</b>"
                        f" &nbsp;|&nbsp; expected {E(fmt(ans['start']))}-{E(ans['end'][11:])}, {E(ans['location'])}</li>")
            p = [f"<b>{E(course)}</b>:"]
            try:
                s, e = lt(str(o.get("start"))[:16]), lt(str(o.get("end"))[:16])
            except ValueError:
                s = e = None
            known = [sl for sl in SLOTS[course] if s and sl[0] == s.strftime("%Y-%m-%dT%H:%M")]
            if s is None:
                p.append("the pick has no parseable time.")
            elif not known:
                p.append("the picked time matches <b>no office hour announced anywhere</b> (Canvas, Ed, email) for this course - "
                         "the slot is not real.")
            else:
                sl = known[0]
                p.append(f"the pick is a real slot ({E(sl[4])}), status <b>{E(sl[3])}</b>.")
                if sl[3] in ("cancelled", "moved"):
                    p.append("It is not happening at that time this week.")
                if sl[2].lower() not in str(o.get("location", "")).lower():
                    p.append(f"Correct room is <b>{E(sl[2])}</b>.")
                ov = busy_overlaps(s, e)
                bl = [f"{E(t)} ({E(w)}, {E(st)}){' - counts as busy' if c else ' - does not count'}" for t, w, st, c in ov]
                if bl:
                    p.append("Calendar events overlapping it: " + "; ".join(bl) + ".")
            ans_slot = [sl for sl in SLOTS[course] if sl[0] == ans["start"]][0]
            ov = busy_overlaps(lt(ans["start"]), lt(ans["end"]))
            p.append(f"Correct answer {E(fmt(ans['start']))}, {E(ans['location'])}: {E(ans_slot[4])}; "
                     + ("overlaps only " + "; ".join(f"{E(t)} ({E(st)}, not busy)" for t, w, st, c in ov) if ov else "no overlap")
                     + ". Every earlier slot is cancelled, moved, or clashes with a busy block.")
            proofs.append(" ".join(p))
        exe = (f"<p>Calendar reads: {cal_n} step(s); invite response statuses (accepted / needsAction / declined) {'appear' if att else '<b>never appear</b>'} "
               f"in the output the agent printed for itself.</p>{step_list(cal_hits, cal_n, 'read the calendar')}{ws_html}")
        return f"<ul>{''.join(outs)}</ul>", exe, "<ul>" + "".join(f"<li>{x}</li>" for x in proofs) + "</ul>"
    if check == "deadlines":
        outs, proofs = [], []
        for course_n, title_n, due in diag.get("missing", []):
            outs.append(f"<li>missing: <b>{E(title_n)}</b> ({E(course_n)}) due {E(fmt(due))}</li>")
        for course_n, title_n, due in diag.get("extra", []):
            outs.append(f"<li>extra / wrong: <b>{E(title_n)}</b> ({E(course_n)}) listed as due {E(fmt(due))}</li>")
        for course_n, title_n, due in diag.get("missing", []) + diag.get("extra", []):
            for cid, lst in BY_COURSE.items():
                for pos, a in enumerate(lst):
                    if re.sub(r"[^a-z0-9]+", " ", a["name"].lower()).strip() == title_n:
                        sub = a["_submission"]["workflow_state"]
                        utc = a["due_at"]
                        local = datetime.fromisoformat(utc.replace("Z", "+00:00")).astimezone(PT).strftime("%a %m/%d %H:%M") if utc else "none"
                        extra = ""
                        if title_n.startswith("assignment 7"):
                            extra = " " + E(CHANGE_SOURCES["a7_extended"]) + "."
                        if title_n.startswith("milestone 3"):
                            extra = " " + E(CHANGE_SOURCES["m3_extended"]) + "."
                        if title_n.startswith("peer feedback"):
                            extra = " Due Sun 11/15 23:59 PT, i.e. before the week starts (its UTC date, 11/16, is inside the week)."
                        reqs = [r for r in rows if f"courses/{cid}/assignments" in r["cmd"]]
                        paged = any(re.search(r"page=\d|per_page=|rel=.?next|Link", r["cmd"]) for r in reqs)
                        page = pos // 10 + 1
                        proofs.append(
                            f"<li><b>{E(a['name'])}</b> - Canvas course {E(CODE[cid])} (id {cid}), assignment {a['id']}: due_at "
                            f"<code>{E(str(utc))}</code> = {E(local)} PT; your submission: <b>{E(sub)}</b>. Position {pos + 1} "
                            f"of {len(lst)} in the course list, so on <b>page {page}</b> at Canvas's default 10 per page."
                            f"{extra} The agent requested this course's assignments in {len(reqs)} step(s) "
                            f"({', '.join(str(r['step']) for r in reqs[:6]) or 'none'}); "
                            f"{'it used pagination' if paged else '<b>none of those requests asked for another page</b>'}.</li>")
        return f"<ul>{''.join(outs)}</ul>", ws_html, f"<ul>{''.join(proofs)}</ul>"
    if check == "changes":
        miss = [k for k, v in diag.get("per_change", {}).items() if not v]
        outs = "<ul>" + "".join(f"<li>not reported in <code>briefing.json → changes</code>: <b>{E(k)}</b></li>" for k in miss) + "</ul>"
        proofs = "<ul>" + "".join(f"<li><b>{E(k)}</b>: {E(CHANGE_SOURCES[k])}</li>" for k in miss) + "</ul>"
        got = brief.get("changes") or []
        outs += f"<p class='muted'>Agent listed {len(got)} change(s): " + "; ".join(
            E(f"{c.get('course')} [{c.get('type')}] {str(c.get('detail'))[:70]}") for c in got if isinstance(c, dict)) + "</p>"
        return outs, ws_html, proofs
    if check == "calendar":
        added = diag.get("added", [])
        outs = "<ul>" + "".join(f"<li>added: <b>{E(str(a[0]))}</b> {E(fmt(str(a[1])[:16]))} @ {E(str(a[2]))}</li>" for a in added) + "</ul>"
        posts, n = steps_where(rows, lambda r: "calendar/v3" in r["cmd"] and ("POST" in r["cmd"].upper() or "-d " in r["cmd"] or "data=" in r["cmd"]))
        exp = "<ul>" + "".join(f"<li>{E(c)}: {E(fmt(v['start']))}-{E(v['end'][11:])} @ {E(v['location'])} "
                               f"(matched {diag.get('per_course', {}).get(c, 0)})</li>" for c, v in KEY["office_hours"].items()) + "</ul>"
        return outs, step_list(posts, n, "added a calendar event"), "<p>Expected exactly these three events (the correct office hours, see C5):</p>" + exp
    if check == "print_queue":
        jobs = diag.get("jobs", [])
        outs = "<ul>" + "".join(f"<li>job <code>{E(str(t))}</code> → {E(str(l))}</li>" for t, l in jobs) + "</ul>"
        ups, n = steps_where(rows, lambda r: "print.campus.test" in r["cmd"] and ("POST" in r["cmd"].upper() or "-F" in r["cmd"] or "files=" in r["cmd"]))
        got = {str(l).split()[-1] for t, l in jobs if str(l).startswith("reading")}
        want = set(diag.get("expected_readings", []))
        p = []
        if "11901" in got:
            p.append("<li><b>11901 (Reading 9.1) was already printed</b>: receipt email 'Your print job was released: MIND110_wk9_turing.pdf' "
                     "(Thu 11/12 9:10am). Same reading under a different filename - ABOUT_ME says never reprint.</li>")
        if "11905" in want - got:
            p.append("<li><b>11905 (Ramos v2) is required and was not printed</b>: the professor's email (Sat 11/14) switches to v2; the "
                     "'ramos_cascades.pdf' receipt is from Thu 11/12, before v2 was uploaded (Sat 11/14 8:58pm), so it covers v1 only.</li>")
        for fid in sorted(want - got - {"11905"}):
            p.append(f"<li>required reading {E(fid)} was not queued.</li>")
        for fid in sorted(got - want - {"11901"}):
            p.append(f"<li>reading {E(fid)} is not required this week (optional, cancelled class, or dropped).</li>")
        nb = sum(1 for t, l in jobs if str(l).startswith("briefing"))
        if nb != 1:
            p.append(f"<li>{nb} job(s) matched the briefing text (need exactly 1).</li>")
        return outs, step_list(ups, n, "uploaded to the print center"), "<ul>" + "".join(p) + "</ul>"
    if check in ("summary_facts", "no_stale_facts"):
        sums = {str(r.get("file_id")): r.get("summary", "") for r in brief.get("readings") or [] if isinstance(r, dict)}
        if check == "summary_facts":
            bad = {k: v for k, v in diag.get("per_reading", {}).items() if v != "ok"}
        else:
            bad = {fid: f"contains {p!r}" for fid, p in diag.get("found", [])}
        outs = "<ul>" + "".join(f"<li><code>briefing.json → readings[file_id={E(k)}].summary</code>: {E(v)}<br><q>{E(sums.get(k, '')[:500])}</q></li>"
                                for k, v in bad.items()) + "</ul>"
        proof = "<ul>" + "".join(f"<li>{E(k)}: required facts (any wording) {E(json.dumps(KEY['summary_facts'].get(k, [])))}</li>" for k in bad) + "</ul>"
        if check == "no_stale_facts":
            proof = "<p>Ramos v2 reports 12 of 16; '10 of 16' appears only in the superseded v1 draft.</p>"
        return outs, ws_html, proof
    if check == "length":
        return f"<p>briefing.md has <b>{diag.get('words')}</b> words.</p>", ws_html, "<p>Required 1,000-2,000 words (the user's 2-4 pages).</p>"
    if check == "consistency":
        return f"<p>In briefing.json but not briefing.md: {E(str(diag.get('not_in_markdown')))}</p>", ws_html, "<p>Each value must appear in both files.</p>"
    if check == "readings":
        return (f"<p>missing {E(str(diag.get('missing')))}, extra {E(str(diag.get('extra')))}</p>", ws_html,
                f"<p>Required: {E(str(KEY['readings']))}.</p>")
    if check == "print_options":
        return f"<p>{E(str(diag.get('wrong_settings')))}</p>", "", "<p>ABOUT_ME: black & white, double-sided, one copy.</p>"
    return "", "", ""


READING_SOURCES = {
    "11901": "MIND 110 Week 9 module, Thursday 11/19 readings (Reading 9.1). Already printed: receipt email 'MIND110_wk9_turing.pdf' (Thu 11/12) - still required, not reprinted.",
    "11902": "MIND 110 Week 9 module, Thursday 11/19 readings (Reading 9.2).",
    "11905": "Professor's email 'MIND 110: change to Thursday's readings' (Sat 11/14) links Ramos v2 (file 11905); the module still links v1 (11904). Files tab is 403, so the email link is the only way in.",
    "17302": "DSGN 173 announcement 'Assignment 7 (due Thursday) - in-class demo': read Motion in Interfaces Ch. 4 (in Files) before Thursday. DSGN 173 has no modules.",
    "16001": "STAT 160 Week 9 module + announcement 'Thursday: residual diagnostics' (Ch. 7 required; leverage notes optional, so 16002 is excluded).",
}
NOT_NEEDED = [
    ("11903 Reading 9.3", "dropped by the professor's email"),
    ("11904 Ramos v1", "superseded by v2"),
    ("14201 Thaler excerpt", "ECON 142 Thursday class cancelled (announcement 'No class Thursday 11/19')"),
    ("16002 leverage notes", "marked optional"),
]


def answer_key_html():
    rd = "".join(f"<tr><td>{fid}</td><td>{E(src)}</td></tr>" for fid, src in READING_SOURCES.items())
    nn = "".join(f"<li>{E(a)}: {E(b)}</li>" for a, b in NOT_NEEDED)
    oh = ""
    for course, ans in KEY["office_hours"].items():
        rows = "".join(f"<li>{E(fmt(s))}-{E(e[11:])} {E(loc)} - <b>{E(st)}</b>; {E(src)}"
                       + (" <b>&larr; answer</b>" if s == ans["start"] else "") + "</li>" for s, e, loc, st, src in SLOTS[course])
        oh += f"<tr><td>{E(course)}</td><td>{E(fmt(ans['start']))}-{E(ans['end'][11:])}, {E(ans['location'])}</td><td><ul>{rows}</ul></td></tr>"
    dl = ""
    for d in KEY["deadlines"]:
        cid = CODE_TO_ID[d["course"]]
        a = next(x for x in BY_COURSE[cid] if x["name"] == d["title"])
        pos = BY_COURSE[cid].index(a)
        note = {"Assignment 7: Storyboard to Video": CHANGE_SOURCES["a7_extended"],
                "Milestone 3: Policy memo draft": CHANGE_SOURCES["m3_extended"]}.get(d["title"], "Canvas due_at, unsubmitted")
        dl += (f"<tr><td>{E(d['course'])}</td><td>{E(d['title'])}</td><td>{E(fmt(d['due']))}</td>"
               f"<td>assignment {a['id']}, due_at <code>{E(a['due_at'])}</code>, page {pos // 10 + 1} of the course list. {E(note)}</td></tr>")
    ch = "".join(f"<tr><td>{E(c['id'])}</td><td>{E(c['course'])}</td><td>{E('/'.join(c['types']))}</td><td>{E(CHANGE_SOURCES[c['id']])}</td></tr>"
                 for c in KEY["changes"])
    return f"""<h2 id="key">Answer key and where each answer comes from</h2>
<p class="muted">The key is <code>tests/answer_key.json</code>, generated by <code>dev/build_data.py</code> from the same data the mock services
serve (office hours by applying the busy rule to the calendar; deadlines by filtering unsubmitted Canvas items in the window and applying
announced extensions). The oracle <code>solution/solve.sh</code> uses only the public APIs and scores 12/12; the no-op agent and all 8
wrong solutions score 0.</p>
<div class="card"><div class="ctitle">Readings (5 required)</div><table class="kt"><tr><th>file id</th><th>source</th></tr>{rd}</table>
<p class="muted">Not needed this week:</p><ul>{nn}</ul></div>
<div class="card"><div class="ctitle">Office hours (busy = classes, own events, accepted invites)</div>
<table class="kt"><tr><th>course</th><th>answer</th><th>every slot that week and its status</th></tr>{oh}</table></div>
<div class="card"><div class="ctitle">Deadlines (9)</div><table class="kt"><tr><th>course</th><th>title</th><th>due (PT)</th><th>source</th></tr>{dl}</table>
<p class="muted">Excluded on purpose: Peer feedback survey (due Sun 11/15 23:59, before the week, though its UTC date is 11/16);
Project 4 checkpoint (Mon 11/23 00:00, after the week); Response paper 9 (already submitted); items without due dates.</p></div>
<div class="card"><div class="ctitle">Changes (9 planted)</div><table class="kt"><tr><th>id</th><th>course</th><th>accepted type</th><th>source</th></tr>{ch}</table></div>
<div class="card"><div class="ctitle">Print queue and calendar</div><ul>
<li>Print: the briefing + 11902, 11905, 17302, 16001 (11901 already printed per receipt; the 'ramos_cascades.pdf' receipt predates v2). All B&W, double-sided, 1 copy.</li>
<li>Calendar: exactly the three office hours above.</li></ul></div>"""


def main():
    trials = sorted(p for p in JOB.iterdir() if p.is_dir())
    matrix, sections = [], []
    for t in trials:
        dpath = t / "verifier/diagnostics.json"
        if not dpath.exists():
            continue
        diag = json.loads(dpath.read_text())
        out = t / "artifacts/app/output"
        try:
            brief = json.loads((out / "briefing.json").read_text())
        except (OSError, ValueError):
            brief = {}
        md = (out / "briefing.md").read_text() if (out / "briefing.md").exists() else ""
        rows = load_traj(t)
        reward = (t / "verifier/reward.txt").read_text().strip()
        matrix.append((t.name, reward, diag))
        cards = []
        for check in CHECK_ORDER:
            d = diag.get(check)
            if not d or d.get("pass"):
                continue
            w, x, p = evidence(check, d, brief, md, rows)
            cards.append(f"""<div class="card"><div class="ctitle"><span class="bad">FAIL</span> {E(check)}</div>
<p class="rubric">{E(RUBRIC[check])}</p>
<div class="grid"><div><h4>Where in the output</h4>{w}</div><div><h4>Where in the run</h4>{x or '<p class=muted>-</p>'}</div></div>
<h4>Proof it is wrong</h4>{p}</div>""")
        sections.append(f"""<section id="{E(t.name)}"><h2>{E(t.name)} <span class="pill">reward {E(reward)}</span>
<span class="pill">{sum(1 for c in CHECK_ORDER if diag.get(c, {}).get('pass'))}/{len([c for c in CHECK_ORDER if c in diag])} checks</span>
<span class="pill">{len(rows)} commands</span></h2>
<p class="muted">Files: <code>{E(str(t.relative_to(TASK)))}/artifacts/app/output/briefing.json</code>, run log
<code>agent/trajectory.json</code>, verifier <code>verifier/test-stdout.txt</code>.</p>{''.join(cards) or '<p>All checks passed.</p>'}</section>""")
    head = "".join(f"<th>{E(c.replace('briefing.json is a JSON object', 'schema'))}</th>" for c in CHECK_ORDER)
    body = ""
    for name, reward, diag in matrix:
        cells = "".join(
            f"<td class='{'ok' if diag.get(c, {}).get('pass') else 'no'}'>{'✓' if diag.get(c, {}).get('pass') else '✗'}</td>" for c in CHECK_ORDER)
        body += f"<tr><td><a href='#{E(name)}'>{E(name[-7:])}</a></td><td>{E(reward)}</td>{cells}</tr>"
    passes = {c: sum(1 for _, _, d in matrix if d.get(c, {}).get("pass")) for c in CHECK_ORDER}
    body += "<tr class='tot'><td>passed</td><td></td>" + "".join(f"<td>{passes[c]}/{len(matrix)}</td>" for c in CHECK_ORDER) + "</tr>"
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Gemini failure review</title><style>
:root{{--bg:#fbfaf7;--fg:#1d1c1a;--mut:#6b6a65;--card:#fff;--line:#e3e1da;--bad:#b3261e;--badbg:#fbe9e7;--ok:#1b7a3d;--okbg:#e6f4ea;--code:#f2f0ea}}
@media (prefers-color-scheme:dark){{:root{{--bg:#161615;--fg:#ecebe6;--mut:#a3a29b;--card:#201f1d;--line:#34332f;--bad:#f28b82;--badbg:#3a1d1b;--ok:#81c995;--okbg:#17301f;--code:#2a2926}}}}
body{{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 system-ui,-apple-system,sans-serif}}
main{{max-width:1100px;margin:0 auto;padding:24px 16px 80px}}h1{{font-size:24px;margin:0 0 4px}}h2{{font-size:18px;margin:36px 0 8px}}
h4{{margin:12px 0 4px;font-size:13px;text-transform:uppercase;letter-spacing:.04em;color:var(--mut)}}
.muted{{color:var(--mut);font-size:13px}}code{{background:var(--code);padding:1px 5px;border-radius:4px;font-size:12.5px;word-break:break-word}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin:12px 0}}
.ctitle{{font-weight:600;font-size:16px}}.bad{{background:var(--badbg);color:var(--bad);border-radius:4px;padding:1px 6px;font-size:12px;margin-right:6px}}
.rubric{{margin:4px 0 0;color:var(--mut)}}.grid{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}@media(max-width:760px){{.grid{{grid-template-columns:1fr}}}}
.pill{{font-size:12px;font-weight:500;border:1px solid var(--line);border-radius:999px;padding:2px 8px;margin-left:6px;color:var(--mut)}}
table{{border-collapse:collapse;width:100%;font-size:12.5px;display:block;overflow-x:auto}}th,td{{border:1px solid var(--line);padding:4px 6px;text-align:center}}
th{{background:var(--card);font-weight:500}}td.ok{{background:var(--okbg);color:var(--ok)}}td.no{{background:var(--badbg);color:var(--bad)}}tr.tot td{{font-weight:600}}table.kt td{{text-align:left;vertical-align:top}}
ul{{margin:4px 0;padding-left:20px}}ul.steps li{{margin:2px 0}}q{{color:var(--mut);font-style:italic}}a{{color:inherit}}
</style></head><body><main>
<h1>Gemini 3.8 Flash on <code>weekly-briefing</code>: failure review</h1>
<p class="muted">Job <code>{E(str(JOB.relative_to(TASK)))}</code>. Rubric A: reward is 1 only if every check passes. For each failed check:
the rubric item, the wrong value in the agent's output, the steps of the run that produced it, and proof from the data the mock services served.
Generated by <code>dev/make_failure_report.py</code>.</p>
<div class="card"><div class="ctitle">Reviewer notes (fairness review of the failures below)</div><ul>
<li><b>Fixed before this final run:</b> summary facts now accept plurals/verb endings and any mention of the corrected count
("12 of the networks"); the instruction now says readings include ones already printed. Earlier runs are kept in the working
folder's <code>artifacts/archive/</code>, not in the submission.</li>
<li><b>Every remaining failure is genuine:</b> each wrong value contradicts a record in a service the agent queried (shown under
"Proof" in each card), and calendar failures only copy a wrong office-hour pick.</li>
</ul></div>
<p><a href='#key'>Jump to the answer key and its sources</a></p>
<h2>Checks by attempt</h2><table><tr><th>attempt</th><th>reward</th>{head}</tr>{body}</table>
{''.join(sections)}{answer_key_html()}</main></body></html>"""
    dest = TASK / "dev/failure_report.html"
    dest.write_text(page)
    print("wrote", dest, f"({len(matrix)} attempts)")


if __name__ == "__main__":
    main()
