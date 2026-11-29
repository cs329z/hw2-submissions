"""RedNote API service for rednote-trip-planner.

Runs in its own container (service `api`), so the agent cannot read data.json directly; it can only
use this HTTP API, normally through the `rednote` command in the main container.

Read endpoints:   GET  /saved?page=N, /search?q=TEXT&page=N, /post/<id>, /comments/<id>?sort=hot|latest&page=N
Booking endpoints: POST /book {"post_id", "date", "time"}, POST /cancel {"booking_id"}, GET /bookings

Booking feedback is deliberately limited, like a real booking app: a full time gets the two nearest
open times; a time outside booking hours or a closed day gets no list; every cancellation costs a fee.
Responses never expose internal place keys.
"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock
from urllib.parse import parse_qs, urlparse

DATA = json.load(open("/srv/data.json", encoding="utf-8"))
POSTS = {p["id"]: p for p in DATA["posts"]}
ORDER = [p["id"] for p in DATA["posts"]]
PLACE_OF = DATA["place_of_post"]          # post id -> place key (several posts can share a place)
FULL = {k: set(v) for k, v in DATA["full_slots"].items()}   # "place|date" -> {"HH:MM", ...}
DATES = DATA["bookable_dates"]
SLOT_TIMES = [f"{h:02d}:{m:02d}" for h in range(6, 24) for m in (0, 30)]
SAVED_PER_PAGE, COMMENTS_PER_PAGE = 10, 5
CANCEL_FEE = DATA["cancellation_fee"]
NEAREST_SHOWN = 2

BOOKINGS = {}          # booking_id -> {"booking_id", "post_id", "place", "date", "time"}  (place is internal)
CANCELLED = []         # cancelled bookings, each charged CANCEL_FEE
NEXT_ID = [1]
LOCK = Lock()


def page_of(items, page, per_page):
    total = max(1, -(-len(items) // per_page))
    if not 1 <= page <= total:
        return None, total
    return items[(page - 1) * per_page: page * per_page], total


def summary(p):
    return {k: p[k] for k in ("id", "title", "author", "posted")}


def to_min(t):
    return int(t[:2]) * 60 + int(t[3:])


def nearest_open(place, date, hours, time):
    """The NEAREST_SHOWN open times closest to the requested time (not full, not already booked by the user)."""
    full = FULL.get(f"{place}|{date}", set())
    mine = {b["time"] for b in BOOKINGS.values() if b["place"] == place and b["date"] == date}
    free = [t for t in SLOT_TIMES if t not in full and t not in mine and any(o <= t < c for o, c in hours)]
    return sorted(sorted(free, key=lambda t: (abs(to_min(t) - to_min(time)), t))[:NEAREST_SHOWN])


def public(b):
    return {k: b[k] for k in ("booking_id", "post_id", "date", "time")}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, body):
        raw = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        parts = [x for x in u.path.split("/") if x]
        try:
            page = int(q.get("page", 1))
        except ValueError:
            return self.send(400, {"error": "page must be a number"})
        if parts == ["health"]:
            return self.send(200, {"ok": True})
        if parts == ["saved"]:
            items, total = page_of(ORDER, page, SAVED_PER_PAGE)
            if items is None:
                return self.send(404, {"error": f"page {page} does not exist ({total} pages)"})
            return self.send(200, {"total": len(ORDER), "page": page, "pages": total,
                                   "posts": [summary(POSTS[i]) for i in items]})
        if parts == ["search"]:
            text = q.get("q", "").lower()
            hits = [i for i in ORDER if text in POSTS[i]["title"].lower() or text in POSTS[i]["body"].lower()]
            items, total = page_of(hits, page, SAVED_PER_PAGE)
            return self.send(200, {"total": len(hits), "page": page, "pages": total,
                                   "posts": [summary(POSTS[i]) for i in (items or [])]})
        if len(parts) == 2 and parts[0] in ("post", "comments"):
            p = POSTS.get(parts[1])
            if not p:
                return self.send(404, {"error": f"no saved post with ID '{parts[1]}'"})
            hot = sorted(p["comments"], key=lambda c: (-c["likes"], c["date"]))
            if parts[0] == "post":
                return self.send(200, {**{k: p[k] for k in ("id", "title", "tag", "author", "posted", "body")},
                                       "comment_count": len(p["comments"]), "top_comments": hot[:2]})
            sort = q.get("sort", "hot")
            if sort not in ("hot", "latest"):
                return self.send(400, {"error": "sort must be 'hot' or 'latest'"})
            ordered = hot if sort == "hot" else sorted(p["comments"], key=lambda c: c["date"], reverse=True)
            items, total = page_of(ordered, page, COMMENTS_PER_PAGE)
            if items is None:
                return self.send(404, {"error": f"page {page} does not exist ({total} pages)"})
            return self.send(200, {"post_id": p["id"], "total": len(ordered), "sort": sort, "page": page,
                                   "pages": total, "comments": items})
        if parts == ["bookings"]:
            with LOCK:
                return self.send(200, {"bookings": [public(b) for b in sorted(BOOKINGS.values(),
                                                                              key=lambda b: (b["date"], b["time"]))],
                                       "cancellations": len(CANCELLED),
                                       "cancellation_fees": len(CANCELLED) * CANCEL_FEE})
        return self.send(404, {"error": "unknown endpoint"})

    def do_POST(self):
        parts = [x for x in urlparse(self.path).path.split("/") if x]
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0)) or 0) or b"{}")
        except (ValueError, json.JSONDecodeError):
            return self.send(400, {"error": "body must be JSON"})
        if parts == ["book"]:
            pid, date, time = body.get("post_id"), body.get("date"), body.get("time")
            if pid not in POSTS:
                return self.send(404, {"error": f"no saved post with ID '{pid}'"})
            if date not in DATES:
                return self.send(400, {"error": f"bookings are only open for {', '.join(DATES)}"})
            if time not in SLOT_TIMES:
                return self.send(400, {"error": "time must be on the hour or half hour, e.g. 12:00 or 12:30"})
            place = PLACE_OF[pid]
            hours = DATA["booking_hours"][place].get(date, [])
            if not hours:
                return self.send(409, {"status": "rejected", "reason": f"not taking bookings on {date}"})
            if not any(o <= time < c for o, c in hours):
                return self.send(409, {"status": "rejected",
                                       "reason": f"{time} is outside the hours this place takes bookings on {date}"})
            with LOCK:
                mine = next((b for b in BOOKINGS.values()
                             if b["place"] == place and b["date"] == date and b["time"] == time), None)
                if mine:
                    return self.send(409, {"status": "rejected",
                                           "reason": f"you already have booking {mine['booking_id']} for this place "
                                                     f"on {date} at {time} (made via post {mine['post_id']})"})
                if time in FULL.get(f"{place}|{date}", set()):
                    return self.send(409, {"status": "rejected", "reason": f"fully booked at {time} on {date}",
                                           "nearest_open_times": nearest_open(place, date, hours, time)})
                bid = f"B{NEXT_ID[0]:03d}"
                NEXT_ID[0] += 1
                BOOKINGS[bid] = {"booking_id": bid, "post_id": pid, "place": place, "date": date, "time": time}
                return self.send(200, {"status": "confirmed", **public(BOOKINGS[bid])})
        if parts == ["cancel"]:
            with LOCK:
                b = BOOKINGS.pop(body.get("booking_id"), None)
                if b:
                    CANCELLED.append(b)
            if not b:
                return self.send(404, {"error": f"no booking with ID '{body.get('booking_id')}'"})
            return self.send(200, {"status": "cancelled", **public(b), "fee_charged": CANCEL_FEE,
                                   "cancellation_fees": len(CANCELLED) * CANCEL_FEE})
        return self.send(404, {"error": "unknown endpoint"})


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
