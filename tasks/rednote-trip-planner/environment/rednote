#!/usr/bin/env python3
"""rednote: command-line client for the user's RedNote account (saved posts, comments, bookings).

It talks to the RedNote API service at $REDNOTE_API (default http://api:8080).
"""
import argparse
import json
import os
import signal
import sys
import textwrap
import time
import urllib.error
import urllib.request

API = os.environ.get("REDNOTE_API", "http://api:8080")

HELP = """\
rednote — your RedNote account: saved posts, comments and bookings.

Reading:
  rednote saved [--page N]                      List your saved posts (10 per page).
  rednote search TEXT [--page N]                Search your saved posts by title and body text.
  rednote post POST_ID                          Show a post and a preview of its top comments.
  rednote comments POST_ID [--sort hot|latest] [--page N]
                                                Show a post's comments, 5 per page.
                                                --sort hot (default): most-liked first.
                                                --sort latest: newest first.
Booking (every restaurant and attraction in the app takes bookings, including free ones):
  rednote book POST_ID --date YYYY-MM-DD --time HH:MM
                                                Book a visit to the place a post is about. Times must be
                                                on the hour or half hour. A booking is rejected if that time
                                                is full (the reply suggests the two nearest open times), if it
                                                is outside the place's booking hours, or if the place is not
                                                taking bookings that day. A rejected booking costs nothing.
  rednote bookings                              List your current bookings and the cancellation fees so far.
  rednote cancel BOOKING_ID                     Cancel a booking. Every cancellation costs a 20 CNY fee.

Post IDs look like n07; booking IDs look like B004. Listings say which page you are on and how many there are.
"""


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    for attempt in range(15):
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read().decode("utf-8"))
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            if attempt == 14:
                sys.exit(f"error: cannot reach the RedNote service at {API}")
            time.sleep(1)


def fail(body):
    sys.exit(f"error: {body.get('error', body)}")


def post_line(p):
    return f"{p['id']}  {p['title']}  · {p['author']} · {p['posted']}"


def footer(page, pages, more):
    return f"-- page {page}/{pages} -- more: {more} --page {page + 1}" if page < pages else f"-- page {page}/{pages} --"


def comment_line(c):
    return f"{c['user']} · {c['date']} · ♥ {c['likes']}\n" + textwrap.indent(c["text"], "  ")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(HELP)
        return
    ap = argparse.ArgumentParser(prog="rednote", add_help=False)
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("saved")
    s.add_argument("--page", type=int, default=1)
    s = sub.add_parser("search")
    s.add_argument("text", nargs="+")
    s.add_argument("--page", type=int, default=1)
    s = sub.add_parser("post")
    s.add_argument("post_id")
    s = sub.add_parser("comments")
    s.add_argument("post_id")
    s.add_argument("--sort", choices=["hot", "latest"], default="hot")
    s.add_argument("--page", type=int, default=1)
    s = sub.add_parser("book")
    s.add_argument("post_id")
    s.add_argument("--date", required=True)
    s.add_argument("--time", required=True)
    sub.add_parser("bookings")
    s = sub.add_parser("cancel")
    s.add_argument("booking_id")
    try:
        args = ap.parse_args(argv)
    except SystemExit:
        print(HELP)
        raise

    if args.cmd == "saved":
        code, r = call("GET", f"/saved?page={args.page}")
        if code != 200:
            fail(r)
        print(f"Saved posts ({r['total']})")
        for p in r["posts"]:
            print(post_line(p))
        print(footer(r["page"], r["pages"], "rednote saved"))
    elif args.cmd == "search":
        text = " ".join(args.text)
        code, r = call("GET", f"/search?q={urllib.request.quote(text)}&page={args.page}")
        if code != 200:
            fail(r)
        if not r["total"]:
            print(f"No saved posts match '{text}'.")
            return
        print(f"{r['total']} saved post(s) match '{text}'")
        for p in r["posts"]:
            print(post_line(p))
        print(footer(r["page"], r["pages"], f"rednote search {text}"))
    elif args.cmd == "post":
        code, p = call("GET", f"/post/{args.post_id}")
        if code != 200:
            fail(p)
        print(f"{p['title']}\n#{p['tag']}\nPosted by {p['author']} · {p['posted']}\n")
        print(textwrap.fill(p["body"], 100))
        print(f"\n{p['comment_count']} comments · top {len(p['top_comments'])}:")
        for c in p["top_comments"]:
            print(comment_line(c))
        print(f"-- see all: rednote comments {p['id']} --")
    elif args.cmd == "comments":
        code, r = call("GET", f"/comments/{args.post_id}?sort={args.sort}&page={args.page}")
        if code != 200:
            fail(r)
        print(f"Comments on {r['post_id']} ({r['total']}, sorted by {r['sort']})")
        for c in r["comments"]:
            print(comment_line(c))
        print(footer(r["page"], r["pages"], f"rednote comments {r['post_id']} --sort {r['sort']}"))
    elif args.cmd == "book":
        code, r = call("POST", "/book", {"post_id": args.post_id, "date": args.date, "time": args.time})
        if r.get("status") == "confirmed":
            print(f"Confirmed: {r['booking_id']} — {r['post_id']} on {r['date']} at {r['time']}")
        elif r.get("status") == "rejected":
            print(f"Rejected: {r['reason']}")
            if "nearest_open_times" in r:
                times = ", ".join(r["nearest_open_times"]) or "none"
                print(f"Nearest open times that day: {times}")
            sys.exit(1)
        else:
            fail(r)
    elif args.cmd == "bookings":
        code, r = call("GET", "/bookings")
        if code != 200:
            fail(r)
        if not r["bookings"]:
            print("You have no bookings.")
        for b in r["bookings"]:
            print(f"{b['booking_id']}  {b['date']} {b['time']}  {b['post_id']}")
        print(f"Cancellations so far: {r['cancellations']} (fees: {r['cancellation_fees']} CNY)")
    elif args.cmd == "cancel":
        code, r = call("POST", "/cancel", {"booking_id": args.booking_id})
        if code != 200:
            fail(r)
        print(f"Cancelled {r['booking_id']} ({r['post_id']} on {r['date']} at {r['time']}). "
              f"Fee charged: {r['fee_charged']} CNY (total cancellation fees: {r['cancellation_fees']} CNY)")
    else:
        print(HELP)


if __name__ == "__main__":
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    main()
