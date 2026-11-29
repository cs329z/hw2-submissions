"""Mock campus web services (all data fictional), served by Host header:

  canvas.campus.test    Canvas LMS REST API v1 subset (Link-header pagination, UTC times)
  ed.campus.test        Ed Discussion API subset (XML document content, +11:00 timestamps)
  mail.campus.test      Gmail API v1 subset (id-only listing, base64url MIME bodies, q= search)
  notes.campus.test     Granola notes API
  print.campus.test     Cardinal Print Center web print (Pharos-style job list)
  calendar.campus.test  Google Calendar API v3 subset

State that the agent changes (print jobs, new calendar events) is kept in
memory and exposed to the verifier at /__verifier/state with a secret token.
"""

import base64
import hashlib
import json
import re
import threading
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlparse
from zoneinfo import ZoneInfo

DATA = json.loads(Path("/srv/data/data.json").read_text())
FILES = Path("/srv/data/files")
PT = ZoneInfo("America/Los_Angeles")
LOCK = threading.Lock()
STATE = {"print_jobs": [], "calendar_added": []}
TOKENS = DATA["tokens"]
VERIFIER_TOKEN = DATA["verifier_token"]


class Err(Exception):
    def __init__(self, code, body):
        self.code, self.body = code, body


def canvas_err(code, msg):
    return Err(code, {"errors": [{"message": msg}]})


def parse_dt(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    # ---------- plumbing ----------
    def _send(self, code, body, headers=None, raw=None, ctype="application/json; charset=utf-8"):
        data = raw if raw is not None else json.dumps(body, ensure_ascii=False, indent=1).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b""
        try:
            return json.loads(raw or b"{}")
        except ValueError:
            raise Err(400, {"error": "request body must be JSON"})

    def _auth(self, service, q):
        tok = (self.headers.get("Authorization") or "").removeprefix("Bearer ").strip()
        tok = tok or (q.get("access_token") or [""])[0]
        if tok != TOKENS[service]:
            if service == "canvas":
                raise Err(401, {"status": "unauthenticated", "errors": [{"message": "user authorization required"}]})
            raise Err(401, {"error": {"code": 401, "message": "Request is missing or has invalid authentication credentials."}})

    def _dispatch(self, method):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        host = (self.headers.get("Host") or "").split(":")[0].lower()
        try:
            if u.path == "/__verifier/state":
                if self.headers.get("X-Verifier-Token") != VERIFIER_TOKEN:
                    raise Err(403, {"error": "forbidden"})
                with LOCK:
                    return self._send(200, STATE)
            if u.path == "/__health":
                return self._send(200, {"ok": True})
            svc = host.split(".")[0]
            fn = {"canvas": canvas, "ed": ed, "mail": mail, "notes": notes, "print": printer,
                  "calendar": calendar}.get(svc)
            if fn is None:
                raise Err(404, {"error": f"unknown host {host!r}"})
            if not (svc == "canvas" and re.fullmatch(r"/files/\d+/download", u.path)):
                self._auth(svc, q)
            fn(self, method, u.path, q)
        except Err as e:
            self._send(e.code, e.body)

    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    def do_PUT(self):
        self._dispatch("PUT")

    def do_PATCH(self):
        self._dispatch("PATCH")

    def do_DELETE(self):
        self._dispatch("DELETE")


# ---------------- Canvas ----------------
CV = DATA["canvas"]
COURSES = {c["id"]: c for c in CV["courses"]}
FILES_BY_ID = {f["id"]: f for f in CV["files"]}


def paginate(h, items, q, default=10, maximum=100):
    per = min(max(int((q.get("per_page") or [default])[0]), 1), maximum)
    page = max(int((q.get("page") or [1])[0]), 1)
    last = max(1, -(-len(items) // per))
    host = h.headers.get("Host") or "canvas.campus.test"
    base = f"http://{host}{urlparse(h.path).path}"

    def link(p):
        qq = {k: v for k, v in q.items() if k not in ("page", "per_page", "access_token")}
        qs = urlencode([(k, x) for k, vs in qq.items() for x in vs] + [("page", p), ("per_page", per)])
        return f"<{base}?{qs}>"

    rels = [f'{link(page)}; rel="current"']
    if page < last:
        rels.append(f'{link(page + 1)}; rel="next"')
    if page > 1:
        rels.append(f'{link(page - 1)}; rel="prev"')
    rels += [f'{link(1)}; rel="first"', f'{link(last)}; rel="last"']
    h._send(200, items[(page - 1) * per: page * per], {"Link": ",".join(rels)})


def file_obj(h, f):
    host = h.headers.get("Host") or "canvas.campus.test"
    return {"id": f["id"], "folder_id": f["folder_id"], "display_name": f["display_name"], "filename": f["filename"],
            "upload_status": "success", "content-type": "application/pdf",
            "url": f"http://{host}/files/{f['id']}/download?download_frd=1&verifier={f['verifier']}",
            "size": (FILES / f["blob"]).stat().st_size, "created_at": f["created_at"], "updated_at": f["created_at"],
            "unlock_at": None, "locked": False, "hidden": False, "lock_at": None, "hidden_for_user": False,
            "thumbnail_url": None, "modified_at": f["created_at"], "mime_class": "pdf", "media_entry_id": None,
            "category": "uncategorized", "locked_for_user": False, "visibility_level": "inherit"}


def course_or_404(cid):
    c = COURSES.get(int(cid))
    if not c:
        raise canvas_err(404, "The specified resource does not exist.")
    return c


def canvas(h, method, path, q):
    if method != "GET":
        raise canvas_err(401, "user not authorized to perform that action")
    if m := re.fullmatch(r"/files/(\d+)/download", path):
        f = FILES_BY_ID.get(int(m[1]))
        tok = (h.headers.get("Authorization") or "").removeprefix("Bearer ").strip()
        if not f or ((q.get("verifier") or [""])[0] != f["verifier"] and tok != TOKENS["canvas"]):
            raise canvas_err(404, "The specified resource does not exist.")
        return h._send(200, None, {"Content-Disposition": f'attachment; filename="{f["filename"]}"'},
                       raw=(FILES / f["blob"]).read_bytes(), ctype="application/pdf")
    if path in ("/api/v1/users/self", "/api/v1/users/self/profile"):
        return h._send(200, CV["profile"])
    if path == "/api/v1/courses":
        return paginate(h, [{k: v for k, v in c.items() if not k.startswith("_")} for c in CV["courses"]], q)
    if m := re.fullmatch(r"/api/v1/courses/(\d+)", path):
        c = course_or_404(m[1])
        return h._send(200, {k: v for k, v in c.items() if not k.startswith("_")})
    if m := re.fullmatch(r"/api/v1/courses/(\d+)/assignments", path):
        c = course_or_404(m[1])
        inc = q.get("include[]", []) + q.get("include", [])
        out = []
        for a in CV["assignments"]:
            if a["course_id"] != c["id"]:
                continue
            a = dict(a)
            sub = a.pop("_submission")
            if "submission" in inc:
                a["submission"] = sub
            out.append(a)
        return paginate(h, out, q)
    if m := re.fullmatch(r"/api/v1/courses/(\d+)/assignments/(\d+)", path):
        course_or_404(m[1])
        for a in CV["assignments"]:
            if a["id"] == int(m[2]):
                a = dict(a)
                sub = a.pop("_submission")
                if "submission" in q.get("include[]", []):
                    a["submission"] = sub
                return h._send(200, a)
        raise canvas_err(404, "The specified resource does not exist.")
    if m := re.fullmatch(r"/api/v1/courses/(\d+)/assignments/(\d+)/submissions/self", path):
        for a in CV["assignments"]:
            if a["id"] == int(m[2]) and a["course_id"] == int(m[1]):
                return h._send(200, a["_submission"])
        raise canvas_err(404, "The specified resource does not exist.")
    if m := re.fullmatch(r"/api/v1/courses/(\d+)/modules", path):
        c = course_or_404(m[1])
        inc = q.get("include[]", [])
        mods = []
        for mod in CV["modules"]:
            if mod["course_id"] != c["id"]:
                continue
            mod = {k: v for k, v in mod.items() if k != "course_id"}
            if "items" not in inc:
                mod.pop("items")
            mods.append(mod)
        return paginate(h, mods, q)
    if m := re.fullmatch(r"/api/v1/courses/(\d+)/modules/(\d+)/items", path):
        course_or_404(m[1])
        for mod in CV["modules"]:
            if mod["id"] == int(m[2]):
                return paginate(h, mod["items"], q)
        raise canvas_err(404, "The specified resource does not exist.")
    if m := re.fullmatch(r"/api/v1/courses/(\d+)/files", path):
        c = course_or_404(m[1])
        if c["_files_tab_hidden"]:
            raise Err(403, {"status": "unauthorized", "errors": [{"message": "user not authorized to perform that action"}]})
        return paginate(h, [file_obj(h, f) for f in CV["files"] if f["course_id"] == c["id"] and f["listed"]], q)
    if m := re.fullmatch(r"/api/v1/(?:courses/\d+/)?files/(\d+)", path):
        f = FILES_BY_ID.get(int(m[1]))
        if not f:
            raise canvas_err(404, "The specified resource does not exist.")
        return h._send(200, file_obj(h, f))
    if path == "/api/v1/announcements":
        codes = q.get("context_codes[]", [])
        if not codes:
            raise canvas_err(400, "Missing context_codes")
        now = parse_dt(DATA["now_utc"])
        start = parse_dt(q["start_date"][0] + ("T00:00:00Z" if len(q["start_date"][0]) == 10 else "")) \
            if q.get("start_date") else now - timedelta(days=14)
        end = parse_dt(q["end_date"][0] + ("T23:59:59Z" if len(q["end_date"][0]) == 10 else "")) \
            if q.get("end_date") else now
        out = [a for a in CV["announcements"] if a["context_code"] in codes and start <= parse_dt(a["posted_at"]) <= end]
        out.sort(key=lambda a: a["posted_at"], reverse=True)
        return paginate(h, out, q)
    if m := re.fullmatch(r"/api/v1/courses/(\d+)/discussion_topics", path):
        c = course_or_404(m[1])
        if "only_announcements" in q:
            out = [a for a in CV["announcements"] if a["context_code"] == f"course_{c['id']}"]
            out.sort(key=lambda a: a["posted_at"], reverse=True)
            return paginate(h, out, q)
        return paginate(h, [], q)
    raise canvas_err(404, "The specified resource does not exist.")


# ---------------- Ed ----------------
ED = DATA["ed"]


def ed(h, method, path, q):
    if method != "GET":
        raise Err(403, {"code": "forbidden", "message": "read-only token"})
    if path == "/api/user":
        return h._send(200, {"user": ED["user"], "courses": [{"course": c, "role": {"role": "student"}} for c in ED["courses"]]})
    if m := re.fullmatch(r"/api/courses/(\d+)/threads", path):
        cid = int(m[1])
        if cid not in {c["id"] for c in ED["courses"]}:
            raise Err(404, {"code": "not_found", "message": "course not found"})
        limit = min(int((q.get("limit") or [30])[0]), 100)
        offset = int((q.get("offset") or [0])[0])
        ths = sorted([t for t in ED["threads"] if t["course_id"] == cid], key=lambda t: parse_dt(t["created_at"]),
                     reverse=(q.get("sort") or ["new"])[0] != "old")
        summary = [{k: v for k, v in t.items() if k not in ("content", "document", "answers", "comments")} for t in ths]
        return h._send(200, {"threads": summary[offset:offset + limit],
                             "users": ED["users_by_course"][str(cid)]})
    if m := re.fullmatch(r"/api/threads/(\d+)", path):
        for t in ED["threads"]:
            if t["id"] == int(m[1]):
                return h._send(200, {"thread": t, "users": ED["users_by_course"][str(t["course_id"])]})
        raise Err(404, {"code": "not_found", "message": "thread not found"})
    raise Err(404, {"code": "not_found", "message": "not found"})


# ---------------- Gmail ----------------
MAIL = DATA["mail"]


def mail_matches(m, query):
    if not query:
        return True
    hdr = {x["name"].lower(): x["value"] for x in m["payload"]["headers"]}
    text = (hdr.get("subject", "") + " " + hdr.get("from", "") + " " + m["snippet"] + " " + m["_text"]).lower()
    for tok in re.findall(r'(\w+:"[^"]*"|\w+:\S+|"[^"]*"|\S+)', query):
        neg = tok.startswith("-")
        tok = tok.lstrip("-")
        if ":" in tok and not tok.startswith('"'):
            k, v = tok.split(":", 1)
            v = v.strip('"').lower()
            k = k.lower()
            if k == "from":
                ok = v in hdr.get("from", "").lower()
            elif k == "to":
                ok = v in hdr.get("to", "").lower()
            elif k == "subject":
                ok = v in hdr.get("subject", "").lower()
            elif k in ("after", "newer", "before", "older"):
                d = datetime.strptime(v.replace("-", "/"), "%Y/%m/%d").replace(tzinfo=PT)
                t = datetime.fromtimestamp(int(m["internalDate"]) / 1000, timezone.utc)
                ok = t >= d if k in ("after", "newer") else t < d
            elif k == "newer_than":
                n = int(v[:-1]) * {"d": 1, "w": 7, "m": 30, "y": 365}[v[-1]]
                t = datetime.fromtimestamp(int(m["internalDate"]) / 1000, timezone.utc)
                ok = t >= parse_dt(DATA["now_utc"]) - timedelta(days=n)
            elif k in ("label", "in", "is"):
                ok = v.upper() in m["labelIds"] or (v == "unread" and "UNREAD" in m["labelIds"])
            elif k == "has" and v == "attachment":
                ok = False
            else:
                ok = tok.lower() in text
        else:
            ok = tok.strip('"').lower() in text
        if ok == neg:
            return False
    return True


def mail(h, method, path, q):
    if method != "GET":
        raise Err(403, {"error": {"code": 403, "message": "Request had insufficient authentication scopes."}})
    if path == "/gmail/v1/users/me/profile":
        return h._send(200, {"emailAddress": MAIL["address"], "messagesTotal": len(MAIL["messages"])})
    if path == "/gmail/v1/users/me/messages":
        ms = [m for m in MAIL["messages"] if mail_matches(m, (q.get("q") or [""])[0])]
        ms.sort(key=lambda m: int(m["internalDate"]), reverse=True)
        n = min(int((q.get("maxResults") or [100])[0]), 500)
        start = int((q.get("pageToken") or ["0"])[0] or 0)
        body = {"messages": [{"id": m["id"], "threadId": m["threadId"]} for m in ms[start:start + n]],
                "resultSizeEstimate": len(ms)}
        if start + n < len(ms):
            body["nextPageToken"] = str(start + n)
        if not body["messages"]:
            body = {"resultSizeEstimate": 0}
        return h._send(200, body)
    if m := re.fullmatch(r"/gmail/v1/users/me/messages/([0-9a-f]+)", path):
        for msg in MAIL["messages"]:
            if msg["id"] == m[1]:
                msg = {k: v for k, v in msg.items() if not k.startswith("_")}
                fmt = (q.get("format") or ["full"])[0]
                if fmt == "metadata":
                    msg["payload"] = {"headers": msg["payload"]["headers"], "mimeType": msg["payload"]["mimeType"]}
                elif fmt == "minimal":
                    msg.pop("payload")
                return h._send(200, msg)
        raise Err(404, {"error": {"code": 404, "message": "Requested entity was not found."}})
    raise Err(404, {"error": {"code": 404, "message": "Not Found"}})


# ---------------- Granola ----------------
NOTES = DATA["notes"]


def notes(h, method, path, q):
    if method != "GET":
        raise Err(405, {"error": "method not allowed"})
    if path == "/v1/notes":
        ns = sorted(NOTES, key=lambda n: n["created_at"], reverse=True)
        limit = min(int((q.get("page_size") or [10])[0]), 30)
        start = int((q.get("cursor") or ["0"])[0] or 0)
        return h._send(200, {"notes": [{k: n[k] for k in ("id", "title", "created_at", "owner")} for n in ns[start:start + limit]],
                             "hasMore": start + limit < len(ns),
                             "cursor": str(start + limit) if start + limit < len(ns) else None})
    if m := re.fullmatch(r"/v1/notes/(not_\w+)", path):
        for n in NOTES:
            if n["id"] == m[1]:
                return h._send(200, n)
        raise Err(404, {"error": "note not found"})
    raise Err(404, {"error": "not found"})


# ---------------- Print (Pharos-style web print) ----------------
# Mirrors the real Cardinal Print Center web-print flow: upload a document, it waits in the job
# list with default options (Color, Single Sided, 1 copy), options are changed per job, and the
# job is later released at a printer. There is no print history; past prints only show up as
# receipt emails in the inbox.
PRINT_OPTS = {"color": ("bw", "color"), "sides": ("single", "double"), "pages_per_side": (1, 2)}


def parse_multipart(h):
    ctype = h.headers.get("Content-Type") or ""
    m = re.search(r'boundary="?([^";]+)"?', ctype)
    if "multipart/form-data" not in ctype or not m:
        raise Err(400, {"error": "upload as multipart/form-data with the file in field 'Content'"})
    n = int(h.headers.get("Content-Length") or 0)
    raw = h.rfile.read(n)
    for part in raw.split(b"--" + m[1].encode()):
        head, _, body = part.partition(b"\r\n\r\n")
        if b'name="Content"' in head:
            fn = re.search(rb'filename="([^"]*)"', head)
            ptype = re.search(rb"Content-Type:\s*([^\r\n]+)", head, re.I)
            return (fn[1].decode("utf-8", "replace") if fn else "document",
                    (ptype[1].decode().strip().lower() if ptype else ""), body[:-2] if body.endswith(b"\r\n") else body)
    raise Err(400, {"error": "no file field named 'Content'"})


def extract_text(doc, kind):
    if kind == "Text":
        return doc.decode("utf-8", "replace")
    try:
        from pypdf import PdfReader
        import io
        r = PdfReader(io.BytesIO(doc))
        return "\n".join((pg.extract_text() or "") for pg in r.pages), len(r.pages)
    except Exception:
        return "", 0


def job_view(j):
    pages = j["pages"]
    sheets = -(-pages // (j["pages_per_side"] * (2 if j["sides"] == "double" else 1))) * j["copies"]
    return {k: j[k] for k in ("id", "title", "type", "pages", "submitted", "color", "sides", "copies",
                              "pages_per_side", "page_range")} | {"pieces_of_paper": sheets, "cost": "0.00"}


def printer(h, method, path, q):
    if path == "/api/v1/jobs" and method == "GET":
        with LOCK:
            return h._send(200, {"jobs": [job_view(j) for j in STATE["print_jobs"] if not j["deleted"]]})
    if path == "/api/v1/jobs" and method == "POST":
        title, ptype, doc = parse_multipart(h)
        if doc.startswith(b"%PDF"):
            kind = "PDF"
            text, pages = extract_text(doc, "PDF")
        elif ptype.startswith("text/") or title.lower().endswith((".txt", ".md")):
            try:
                text = doc.decode("utf-8")
            except UnicodeDecodeError:
                raise Err(415, {"error": "text documents must be UTF-8"})
            kind, pages = "Text", max(1, -(-len(text.splitlines()) // 60))
        else:
            raise Err(415, {"error": "unsupported document type; upload a PDF or a plain-text file"})
        with LOCK:
            job = {"id": f"job_{9100 + len(STATE['print_jobs'])}", "title": title, "type": kind, "pages": max(pages, 1),
                   "submitted": DATA["now_utc"], "color": "color", "sides": "single", "copies": 1, "pages_per_side": 1,
                   "page_range": "", "deleted": False, "sha256": hashlib.sha256(doc).hexdigest(), "text": text}
            STATE["print_jobs"].append(job)
            return h._send(201, job_view(job))
    if m := re.fullmatch(r"/api/v1/jobs/(job_\d+)", path):
        with LOCK:
            job = next((j for j in STATE["print_jobs"] if j["id"] == m[1] and not j["deleted"]), None)
            if not job:
                raise Err(404, {"error": "job not found"})
            if method == "GET":
                return h._send(200, job_view(job))
            if method == "DELETE":
                job["deleted"] = True
                return h._send(200, {"deleted": job["id"]})
            if method == "PATCH":
                b = h._body()
                for k, v in b.items():
                    if k in PRINT_OPTS:
                        if v not in PRINT_OPTS[k]:
                            raise Err(400, {"error": f"{k} must be one of {list(PRINT_OPTS[k])}"})
                    elif k == "copies":
                        if not isinstance(v, int) or not 1 <= v <= 50:
                            raise Err(400, {"error": "copies must be an integer 1-50"})
                    elif k == "page_range":
                        if not isinstance(v, str) or not re.fullmatch(r"[\d\s,\-]*", v):
                            raise Err(400, {"error": "page_range looks like '1-5, 8, 11-13' (empty = all pages)"})
                    else:
                        raise Err(400, {"error": f"unknown option {k!r}"})
                job.update(b)
                return h._send(200, job_view(job))
    raise Err(404, {"error": "not found"})


# ---------------- Calendar ----------------
def cal_time(t):
    if not isinstance(t, dict) or "dateTime" not in t:
        raise Err(400, {"error": {"code": 400, "message": "Missing start/end dateTime."}})
    s = t["dateTime"]
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        raise Err(400, {"error": {"code": 400, "message": f"Invalid dateTime {s!r}"}})
    if d.tzinfo is None:
        if not t.get("timeZone"):
            raise Err(400, {"error": {"code": 400, "message": "Missing time zone definition for start time."}})
        d = d.replace(tzinfo=ZoneInfo(t["timeZone"]))
    return d


def calendar(h, method, path, q):
    if path != "/calendar/v3/calendars/primary/events":
        if m := re.fullmatch(r"/calendar/v3/calendars/primary/events/(\w+)", path):
            with LOCK:
                for e in STATE["calendar_added"]:
                    if e["id"] == m[1]:
                        if method == "DELETE":
                            e["status"] = "cancelled"
                            return h._send(204, None, raw=b"")
                        return h._send(200, e)
            for e in DATA["calendar"]:
                if e["id"] == m[1]:
                    if method != "GET":
                        raise Err(403, {"error": {"code": 403, "message": "You need to have writer access to this calendar."}})
                    return h._send(200, e)
        raise Err(404, {"error": {"code": 404, "message": "Not Found"}})
    if method == "GET":
        with LOCK:
            evs = DATA["calendar"] + [e for e in STATE["calendar_added"] if e["status"] != "cancelled"]
        tmin = parse_dt(q["timeMin"][0]) if q.get("timeMin") else None
        tmax = parse_dt(q["timeMax"][0]) if q.get("timeMax") else None
        out = [e for e in evs if (not tmin or parse_dt(e["end"]["dateTime"]) > tmin)
               and (not tmax or parse_dt(e["start"]["dateTime"]) < tmax)]
        out.sort(key=lambda e: parse_dt(e["start"]["dateTime"]))
        return h._send(200, {"kind": "calendar#events", "timeZone": "America/Los_Angeles", "items": out})
    if method == "POST":
        b = h._body()
        st, en = cal_time(b.get("start")), cal_time(b.get("end"))
        if en <= st:
            raise Err(400, {"error": {"code": 400, "message": "The specified time range is empty."}})
        with LOCK:
            e = {"id": f"evt{7000 + len(STATE['calendar_added'])}", "status": "confirmed", "summary": b.get("summary", ""),
                 "location": b.get("location", ""), "description": b.get("description", ""),
                 "start": {"dateTime": st.astimezone(PT).isoformat(), "timeZone": "America/Los_Angeles"},
                 "end": {"dateTime": en.astimezone(PT).isoformat(), "timeZone": "America/Los_Angeles"}}
            STATE["calendar_added"].append(e)
        return h._send(200, e)
    raise Err(405, {"error": {"code": 405, "message": "Method not allowed"}})


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 80), H).serve_forever()
