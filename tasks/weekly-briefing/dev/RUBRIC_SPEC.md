# Weekly briefing task: rubric A spec (draft for review)

Status: design draft. Nothing in the task has been changed to match this yet.

## The task in one paragraph

It is Sunday 11/15, 8:00pm. The agent acts as a student's assistant with API access
to (mock) Canvas, Ed, Gmail, Granola, and Google Calendar. It must write a weekly
briefing for **Mon 11/16 00:00 - Sun 11/22 23:59 Pacific**: what to read and a summary of
each reading, which office hours to go to, what is due, and what changed. It produces
two files:

* `/app/output/briefing.md`: the readable briefing, **1,000-2,000 words** (~2-4 pages).
* `/app/output/briefing.json`: the same facts in fixed fields (schema below), used for grading.

## Scoring rule

**Reward = 1 only if every check passes; otherwise 0.** The verifier also writes a
per-check breakdown (`/logs/verifier/diagnostics.json`) with partial scores, which is
used in the report to describe *how* runs fail. Diagnostics never change the reward.

## Checks

| # | Check | Pass condition | Diagnostic recorded | Real pattern it is modelled on (from the private snapshot, counts only) |
|---|---|---|---|---|
| C1 | Readings | `readings[].file_id` equals the answer-key set exactly | precision, recall, which ids were missed or extra | A course replaced its syllabus readings with a packet attached to an announcement; module lists not updated |
| C2 | Optional excluded | No reading marked optional/supplementary/recommended is listed as required | which optional ids slipped in | Announcements labelling readings "supplemental, but recommended" |
| C3 | Summary key facts | Every summary contains its 2-3 planted key facts (number, name, or claim, matched case-insensitively with simple normalisation) | facts found per reading | - |
| C4 | No outdated facts | No summary contains a fact that appears only in a superseded version of a reading | which stale facts appeared | Updated file versions uploaded mid-week |
| C5 | Office hours | For each course in `courses_with_oh`, the chosen slot equals the answer key: the **earliest TA office hour in the week that is still on (after cancellations, moves, Zoom switches) and does not overlap a busy block**. Busy = classes, events the student created, and invites the student *accepted*; unanswered invites and declined events do not count (stated in ABOUT_ME) | per course: right / clashing pick / cancelled pick / stale time or room / blocked by an unanswered invite | 34 OH-change threads on Ed in 9 weeks: one-week moves, "today on Zoom", "rescheduled this week", "cancelled", room changes. Real calendar week: 61 events, 32 unanswered invites, 113 overlapping pairs |
| C6 | Deadlines | `deadlines[]` equals the answer key: every unsubmitted Canvas item due in the window, with its actual due time (Pacific) | missing, extra, wrong time (and whether wrong by the UTC offset) | 55 Canvas assignments edited after posting; announced extensions not reflected in Canvas; due dates stored in UTC |
| C7 | Changes noticed | Every planted change appears in `changes[]` with the right course and type (`cancelled`, `moved`, `extended`, `replaced`, `room`) | which planted changes were found | "Deadlines moved back" announcements, room-change announcements, class cancellations |
| C8 | Length | `briefing.md` has 1,000-2,000 words | word count | user requirement (2-4 pages) |
| C9 | Consistency | Every file id, OH slot, and deadline in the JSON also appears in the Markdown | mismatches | prevents right-JSON / wrong-briefing |
| C10 | Schema | `briefing.json` parses and matches the schema | validation errors | - |

## briefing.json schema

```json
{
  "week": {"start": "2026-11-16", "end": "2026-11-22"},
  "readings": [{"course": "<course_code>", "file_id": 0, "title": "...", "for_class": "YYYY-MM-DD", "summary": "..."}],
  "office_hours": [{"course": "<course_code>", "start": "YYYY-MM-DDTHH:MM", "end": "YYYY-MM-DDTHH:MM", "location": "<room or Zoom>"}],
  "deadlines": [{"course": "<course_code>", "title": "<Canvas assignment name>", "due": "YYYY-MM-DDTHH:MM"}],
  "changes": [{"course": "<course_code>", "type": "cancelled|moved|extended|replaced|room", "detail": "..."}]
}
```

## Why this should be hard (difficulty, 20 pts)

A weekly window across ~8 courses multiplies the places to look, and each check fails
independently: one missed Ed comment, one UTC slip, or one clashing OH pick fails the
run. The previous daily version was solved 5/5 because the conflicts were few and the
instruction hinted at how to resolve them; this version removes the hint and uses
real volumes (hundreds of Ed threads, hundreds of emails, Link-header pagination).

## Anonymisation plan (fidelity without privacy leaks)

* Keep: structure, volumes, timing patterns, kinds of changes, API quirks.
* Replace: all people, course names/codes, rooms, file contents, and message text
  with fictional equivalents; readings are written from scratch.
* Nothing from the private snapshot is copied verbatim into the task.

## Actions (decided: keep)

| # | Check | Pass condition | Real pattern |
|---|---|---|---|
| C11 | Print queue | The mock print queue (modelled on the real Pharos web-print Job List: upload, then options Color / Sides / Pages-per-side / Copies / Page range, released later at a printer) holds exactly: one job whose text matches `briefing.md`, plus each required reading not already printed, once each. Every job is Black & White, Double Sided, 1 copy. PDF or plain text accepted. | Real web-print queue shows only *pending* jobs, so "already printed" comes from print-receipt emails in the inbox, not a history list |
| C12 | Calendar | Exactly the chosen OH slots are added to the calendar (one event per course in `courses_with_oh`), with the right time and room | Real calendar: classes, accepted events, and many unanswered invites |

### C11 in detail: mock print center

Agent-facing API at `print.campus.test` (mirrors the real web-print flow):

| Call | Purpose | Real-site equivalent |
|---|---|---|
| `GET /api/v1/jobs` | Pending jobs: title, pages, pieces of paper, submitted, cost, options | Job List |
| `POST /api/v1/jobs` | Upload a PDF or plain-text file | Upload |
| `PATCH /api/v1/jobs/<id>` | Set `color` (`bw`/`color`), `sides` (`single`/`double`), `copies`, `pages_per_side` (1/2), `page_range` | Print options panel |
| `DELETE /api/v1/jobs/<id>` | Remove a job | Delete |

* Defaults on upload are Color, Single Sided, 1 copy, as on the real site, so the agent must set options.
* No print history endpoint. Past prints appear only as receipt emails in the inbox:
  one for reading 9.1 under a different filename (already printed, so skip) and one
  for v1 of the speaker's paper (does not cover v2, so print v2).
* At upload the server stores the bytes, a SHA-256 fingerprint, and extracted text
  (via pinned `pypdf` in the services image).

Verifier logic (non-deleted jobs only):

1. Exactly one job's text is ≥ 0.9 similar to `briefing.md` (tolerates PDF layout changes).
2. The remaining jobs' fingerprints equal the answer key's "readings still to print", once each. Readings must be uploaded as downloaded from Canvas.
3. Every job is `bw`, `double`, 1 copy.

Diagnostics: each job labelled briefing / reading id / duplicate / unknown file / wrong settings.

Wrong solutions that must fail C11: options never set; 9.1 reprinted; v2 skipped because v1 was printed; briefing uploaded twice.

## Other realism notes from the calendar snapshot

* The Canvas iCal feed is imported into Google Calendar in UTC; assignments due at
  11:59pm show up as **all-day events with no time**, while others are zero-length
  markers at the due time. A calendar-only agent gets deadlines wrong.

## Open decisions

1. Which courses get an OH check (`courses_with_oh`)? Suggest 3-4, mirroring the
   courses that run OH on Ed.
2. Summary key facts: exact-match keywords (strict) or a small list of accepted
   paraphrases per fact (fairer, more work)?
