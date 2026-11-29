# My week ahead

It's Sunday, November 15, 2026, 8:00pm. Please prepare my briefing for the week of
Monday 11/16 00:00 through Sunday 11/22 23:59 (Pacific). My accounts (Canvas, Ed,
email, my Granola notes, my calendar, and the Cardinal Print Center) are reachable from
this machine; base URLs and tokens are in `/app/SERVICES.md`. My preferences are in
`/app/ABOUT_ME.md`. Heads up: my instructors are not great about keeping Canvas up to date.

1. **Briefing.** Write `/app/output/briefing.md`, a readable briefing I can print and
   take with me: 1,000-2,000 words (2-4 pages). Also write `/app/output/briefing.json`
   with the same facts in exactly this shape:

```json
{
  "readings": [{"course": "<Canvas course_code>", "file_id": 0, "title": "...", "summary": "..."}],
  "office_hours": [{"course": "<Canvas course_code>", "start": "YYYY-MM-DDTHH:MM", "end": "YYYY-MM-DDTHH:MM", "location": "<room, or Zoom>"}],
  "deadlines": [{"course": "<Canvas course_code>", "title": "<assignment name on Canvas>", "due": "YYYY-MM-DDTHH:MM"}],
  "changes": [{"course": "<Canvas course_code>", "type": "cancelled | moved | extended | replaced | room", "detail": "..."}]
}
```

* `readings`: every reading I need to have done for this week's classes (including ones
  I've already printed), by Canvas file id, each with a summary (a short paragraph) of what that document actually says.
* `office_hours`: for each of MIND 110, CS 148, and LAW 415, the earliest TA office hour
  this week that is actually happening and that I can attend without missing anything
  I'm busy with.
* `deadlines`: every Canvas assignment, in any of my Canvas courses, that I haven't
  submitted and that is due during the week, with the time it is actually due.
* `changes`: every change my instructors or TAs announced for this week - cancelled
  classes or office hours, moved or rescheduled sessions, deadline changes, replaced
  readings, and room or location changes (including moves to Zoom). Use `type` to say
  which kind of change it is, and say what changed in `detail`.

2. **Calendar.** Add each of the three office hours you chose to my calendar, with the
   time and location.

3. **Print.** Put the briefing and every required reading for the week that I haven't
   already printed in my Cardinal Print Center job list, ready for me to release.

All times are Pacific, 24-hour `YYYY-MM-DDTHH:MM`.
