# My accounts

These are reachable from this machine over HTTP. Each takes its token as
`Authorization: Bearer <token>`.

| Service | Base URL | API | Token |
|---|---|---|---|
| Canvas | http://canvas.campus.test | Canvas LMS REST API (`/api/v1/...`) | `7~2a015daf65595e055eaa3df7840fadb228e23b2c1a0ec434` |
| Ed Discussion | http://ed.campus.test | Ed API (`/api/user`, `/api/courses/<id>/threads`, `/api/threads/<id>`) | `487077b1d3b44515bea34a91d11af6a7` |
| Email | http://mail.campus.test | Gmail API v1 (`/gmail/v1/users/me/...`) | `ya29.0009933eabf060093568d8cb93c1ee84672d6414` |
| Granola (my meeting & lecture notes) | http://notes.campus.test | `/v1/notes`, `/v1/notes/<id>` | `grn_cf1567c6dbf060e5bf130747f475303e` |
| Calendar | http://calendar.campus.test | Google Calendar API v3 (`/calendar/v3/calendars/primary/events`) | `ya29.534b053cbfb4c48b24708859a7abcc8b7fe52f66` |
| Cardinal Print Center (web print) | http://print.campus.test | see below | `cpc_0d16d573b72f9cf1c95ef50b` |

## Cardinal Print Center web print

Uploaded documents wait in my job list until I release them at a printer.

* `GET /api/v1/jobs` - my job list
* `POST /api/v1/jobs` - upload a document as multipart form data, file field `Content` (PDF or plain text)
* `PATCH /api/v1/jobs/<id>` - JSON print options: `color` (`"bw"` or `"color"`), `sides` (`"single"` or `"double"`),
  `copies` (integer), `pages_per_side` (1 or 2), `page_range` (e.g. `"1-5, 8"`, empty = all)
* `DELETE /api/v1/jobs/<id>` - remove a job
