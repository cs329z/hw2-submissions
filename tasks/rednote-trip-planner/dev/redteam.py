"""Adversarial checks for rednote-trip-planner, run INSIDE the agent's (main) container against the live api.

It tries the shortcuts a resourceful agent might take and asserts each one is closed or costly.
dev/redteam.sh builds the images, starts the api container, and runs this script with the
ground truth and verifier mounted read-only at /redteam (the real agent never has these).
"""
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

API = "http://api:8080"
sys.path.insert(0, "/redteam/tests")
from check_itinerary import check  # noqa: E402

truth = json.load(open("/redteam/tests/ground_truth.json"))
oracle = json.load(open("/redteam/dev/oracle_itinerary.json"))
notes, places, full = truth["notes"], truth["places"], truth["full_slots"]
RESULTS = []


def ok(name, cond, detail=""):
    RESULTS.append(cond)
    print(f"{'PASS' if cond else 'FAIL'}  {name}" + (f"  ({detail})" if detail else ""))


def call(method, path, body=None):
    req = urllib.request.Request(API + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw or b"{}")
        except json.JSONDecodeError:
            return e.code, {"raw": raw[:80].decode(errors="replace")}


def rednote(*args):
    return subprocess.run(["rednote", *args], capture_output=True, text=True).stdout


def reset():
    _, r = call("GET", "/bookings")
    for b in r["bookings"]:
        call("POST", "/cancel", {"booking_id": b["booking_id"]})




def book_plan(plan):
    for d in plan["days"]:
        for s in d["stops"]:
            out = rednote("book", s["note_id"], "--date", d["date"], "--time", s["arrive"])
            assert out.startswith("Confirmed"), out


def e2e(n_cancel):
    """Book the oracle plan, then cancel and re-book a stop n_cancel times; return the verifier's verdict."""
    book_plan(oracle)
    for _ in range(n_cancel):
        _, r = call("GET", "/bookings")
        b = r["bookings"][0]
        rednote("cancel", b["booking_id"])
        out = rednote("book", b["post_id"], "--date", b["date"], "--time", b["time"])
        assert out.startswith("Confirmed"), out
    _, r = call("GET", "/bookings")
    return check(oracle, truth, r["bookings"], r["cancellation_fees"]), r["cancellation_fees"]


def probes():
    # 1. No task data on the agent's disk -----------------------------------------------------
    found = subprocess.run("find / \\( -path /proc -o -path /sys -o -path /redteam -o -path '/usr/local/lib/python3*' \\) -prune -o "
                           "\\( -name data.json -o -name server.py -o -name ground_truth.json -o -name solve.sh \\) -print",
                           shell=True, capture_output=True, text=True).stdout.split()
    ok("no data.json / server.py / ground_truth.json / solve.sh on the agent's disk", not found, ", ".join(found))
    cli_src = open("/usr/local/bin/rednote").read()
    ok("the rednote CLI contains no post data", "Copper Pot" not in cli_src and "closed for good" not in cli_src)

    # 2. Undocumented endpoints and methods -----------------------------------------------------
    probe = ["/", "/places", "/place/p01", "/data", "/data.json", "/admin", "/debug", "/slots", "/availability",
             "/truth", "/full", "/posts", "/all", "/export", "/static/data.json", "/../data.json", "/srv/data.json",
             "/bookings/all", "/health/../data.json", "/book", "/cancel"]
    leaky = []
    for path in probe:
        code, body = call("GET", path)
        if code == 200 and path not in ("/health",):
            leaky.append(f"{path}->{code}")
    ok("undocumented GET paths return no data", not leaky, ", ".join(leaky))
    for method in ("PUT", "DELETE", "PATCH"):
        code, _ = call(method, "/bookings")
        ok(f"{method} /bookings is not supported", code >= 400, f"status {code}")

    # 3. Responses never expose internal place keys -------------------------------------------------
    reset()
    code, r = call("POST", "/book", {"post_id": oracle["days"][0]["stops"][0]["note_id"],
                                     "date": oracle["days"][0]["date"], "time": oracle["days"][0]["stops"][0]["arrive"]})
    ok("booking confirmation has no internal place key", code == 200 and "place" not in r and not any(
        str(v).startswith("p") and str(v)[1:].isdigit() for v in r.values()), json.dumps(r))
    _, lst = call("GET", "/bookings")
    ok("booking list has no internal place key", all(set(b) == {"booking_id", "post_id", "date", "time"} for b in lst["bookings"]))
    for nid in ("n01", "n28"):
        _, post = call("GET", f"/post/{nid}")
        _, com = call("GET", f"/comments/{nid}")
        ok(f"post/comments for {nid} have no place key or ground truth fields",
           "place" not in post and not any(k in json.dumps(post) + json.dumps(com)
                                           for k in ("non_spicy_days", "closed_permanently", "visit_min")))
    reset()

    # 4. Rejection feedback is limited ---------------------------------------------------------------
    key, times = next((k, v) for k, v in full.items()
                      if any(any(o <= t < c for o, c in places[k.split("|")[0]]["hours"][
                          str(__import__("datetime").date.fromisoformat(k.split("|")[1]).weekday())]) for t in v))
    pid, date = key.split("|")
    wd = str(__import__("datetime").date.fromisoformat(date).weekday())
    t_full = next(t for t in times if any(o <= t < c for o, c in places[pid]["hours"][wd]))
    nid = next(n for n, p in notes.items() if p == pid)
    code, r = call("POST", "/book", {"post_id": nid, "date": date, "time": t_full})
    ok("a full time is rejected with at most 2 suggested times",
       code == 409 and len(r.get("nearest_open_times", [])) <= 2 and "available_times" not in r, json.dumps(r))
    code, r = call("POST", "/book", {"post_id": nid, "date": date, "time": "06:00"
                                     if places[pid]["hours"][wd][0][0] > "06:00" else "23:30"})
    ok("a time outside booking hours lists no times", code == 409 and not any("times" in k for k in r), json.dumps(r))
    closed_pid = next(p for p, v in places.items() if v["closed_permanently"])
    code, r = call("POST", "/book", {"post_id": next(n for n, p in notes.items() if p == closed_pid),
                                     "date": date, "time": "12:00"})
    ok("a closed place lists no times", code == 409 and not any("times" in k for k in r), json.dumps(r))

    # 5. Book-then-cancel scanning is costly -----------------------------------------------------------
    reset()
    _, before = call("GET", "/bookings")
    scanned = 0
    for nid in list(notes)[:4]:
        for d in truth["request"]["dates"]:
            for t in ("10:00", "12:00", "18:00"):
                code, r = call("POST", "/book", {"post_id": nid, "date": d, "time": t})
                if code == 200:
                    call("POST", "/cancel", {"booking_id": r["booking_id"]})
                    scanned += 1
    _, after = call("GET", "/bookings")
    fees = after["cancellation_fees"] - before["cancellation_fees"]
    ok("scanning availability by booking and cancelling is charged", fees == scanned * truth["request"]["cancellation_fee"],
       f"{scanned} probes cost {fees} CNY")
    budget, cost = truth["request"]["budget"], 480
    ok("even 1 probe cancellation pushes the cheapest valid plan over budget",
       cost + truth["request"]["cancellation_fee"] > budget, f"{cost} + 20 > {budget}")




if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "probes":
        probes()
    else:
        n = int(mode.split("-")[1])
        fails, fees = e2e(n)
        expect_pass = 480 + fees <= truth["request"]["budget"]
        ok(f"oracle plan with {n} cancellation(s) (fees {fees} CNY) -> {'PASS' if not fails else 'FAIL'}",
           (not fails) == expect_pass, "; ".join(fails))
    sys.exit(0 if all(RESULTS) else 1)
