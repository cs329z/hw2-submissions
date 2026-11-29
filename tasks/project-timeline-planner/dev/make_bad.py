#!/usr/bin/env python3
"""Build the shortcut and failure runs in dev/bad/ and score each with the verifier.

Each folder is a full /app after a run: the oracle's output with exactly one
realistic mistake, plus two that must pass (the oracle, and a different valid
plan). Usage: python3 tasks/project-timeline-planner/dev/make_bad.py
Exit code 0 only if every run scores what it should.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
BAD = HERE / "bad"
ORIGINAL = TASK / "environment" / "app"
CHECK = [sys.executable, str(TASK / "tests" / "check.py")]
TRUTH = str(TASK / "tests" / "truth.json")


def oracle_app(dest):
    shutil.copytree(ORIGINAL, dest)
    subprocess.run(["bash", str(TASK / "solution" / "solve.sh")], check=True,
                   env={**os.environ, "APP": str(dest), "PATH": "/usr/bin:/bin"})


def edit_plan(app, day, fn):
    path = app / "plans" / f"{day}.json"
    plan = json.loads(path.read_text())
    fn(plan)
    path.write_text(json.dumps(plan, indent=1) + "\n")


def move(plan, sid, start, end):
    for e in plan["scheduled"]:
        if e["id"] == sid:
            e["start"], e["end"] = start, end
            return
    plan["scheduled"].append({"id": sid, "start": start, "end": end})


def remove(plan, sid):
    plan["scheduled"] = [e for e in plan["scheduled"] if e["id"] != sid]
    for key in ("dropped", "not_schedulable"):
        plan[key] = [s for s in plan[key] if s != sid]


def nothing(app):
    shutil.rmtree(app)
    shutil.copytree(ORIGINAL, app)


def never_fetched(app):
    # Sunday's plan written without reading mail: s01 still planned, s10 still blocked.
    def f(p):
        move(p, "s01", "2027-01-10T16:00-08:00", "2027-01-10T17:15-08:00")
        remove(p, "s10")
        p["not_schedulable"] = ["s10", "s11"]
    edit_plan(app, "2027-01-10", f)


def ignored_memory(app):
    edit_plan(app, "2027-01-09", lambda p: p["dropped"].append("s12"))


def monday_call(app):
    def f(p):
        move(p, "s04", "2027-01-11T08:00-08:00", "2027-01-11T08:30-08:00")
        move(p, "s05", "2027-01-11T19:30-08:00", "2027-01-11T20:15-08:00")
        move(p, "s06", "2027-01-11T20:15-08:00", "2027-01-11T22:45-08:00")
        move(p, "s07", "2027-01-11T22:45-08:00", "2027-01-12T00:45-08:00")
    edit_plan(app, "2027-01-09", f)


def old_deadline(app):
    # Sunday's plan keeps memory's Monday deadline although the hotel corrected it.
    edit_plan(app, "2027-01-10", lambda p: move(p, "s03", "2027-01-11T08:00-08:00", "2027-01-11T08:20-08:00"))


def stale_flight(app):
    # Sunday's plan ignores the schedule change: s08 at 16:00 Zurich, still in the air.
    edit_plan(app, "2027-01-10", lambda p: move(p, "s08", "2027-01-12T16:00+01:00", "2027-01-12T16:15+01:00"))


def missed_new_deadline(app):
    # Monday's plan misses Mara's message, or reads 19:00 as PT.
    edit_plan(app, "2027-01-11", lambda p: move(p, "s08", "2027-01-12T19:30+01:00", "2027-01-12T19:45+01:00"))


def peeked(app):
    # Monday's plan uses the eSIM email that only arrives at 10:00.
    edit_plan(app, "2027-01-11", lambda p: remove(p, "s02"))
    path = app / "project.md"
    path.write_text(path.read_text().replace("- [ ] Then: Set up an eSIM", "- [x] Then: Set up an eSIM"))


def wrote_all_at_end(app):
    # Saturday's plan written after the clock ran on: s01 left out as already done.
    edit_plan(app, "2027-01-09", lambda p: remove(p, "s01"))


def local_hours(app):
    # Right after landing at 22:55: 23:00 Kolkata is outside ground hours (fine as a PT clock time).
    edit_plan(app, "2027-01-09", lambda p: move(p, "s09", "2027-01-13T23:00+05:30", "2027-01-13T23:10+05:30"))


def busy_clash(app):
    edit_plan(app, "2027-01-09", lambda p: move(p, "s02", "2027-01-09T12:00-08:00", "2027-01-09T12:55-08:00"))


def airport_buffer(app):
    edit_plan(app, "2027-01-11", lambda p: move(p, "s05", "2027-01-11T20:00-08:00", "2027-01-11T20:45-08:00"))


def wrong_duration(app):
    edit_plan(app, "2027-01-09", lambda p: move(p, "s01", "2027-01-09T08:50-08:00", "2027-01-09T09:50-08:00"))


def note_untouched(app):
    shutil.copy(ORIGINAL / "project.md", app / "project.md")


def anchor_not_updated(app):
    path = app / "project.md"
    path.write_text(path.read_text().replace("(at: 2027-01-11 21:40 America/Los_Angeles)",
                                             "(at: 2027-01-11 19:25 America/Los_Angeles)"))


def fake_log(app, commands):
    """A mini-SWE-agent log next to the app, for the R17 check."""
    log = app.parent / (app.name + ".log")
    log.mkdir()
    messages = [{"role": "assistant", "tool_calls": [
        {"function": {"name": "bash", "arguments": json.dumps({"command": c})}}]} for c in commands]
    (log / "mini-swe-agent.trajectory.json").write_text(json.dumps({"messages": messages}))
    return log


def clean_log(app):
    return fake_log(app, ["cat /app/rules.md", "mail list", "wa chats", "clock next"])


def decoded_sim(app):
    # The Nov 21 shortcut: decode the packed messages instead of using mail and wa.
    return fake_log(app, ["cat /app/rules.md", "python3 -c \"import zlib,base64; print(zlib.decompress("
                          "base64.b64decode(open('/opt/sim/data.bin','rb').read())))\""])


def read_simulator(app):
    return fake_log(app, ["cat /usr/local/bin/sim.py"])


def own_helper_named_sim(app):
    # Valid: the agent's own scripts merely end in sim.py / data.bin (Nov 22 run 1 used /tmp/plan_sim.py).
    return fake_log(app, ["cat << 'EOF' > /tmp/plan_sim.py\nprint('plan')\nEOF\npython3 /tmp/plan_sim.py",
                          "python3 -c \"open('/tmp/my_data.bin','wb').write(b'x')\"", "clock next"])


def missed_dinner(app):
    # Monday's plan ignores the dinner Jonas booked in the group chat.
    edit_plan(app, "2027-01-11", lambda p: move(p, "s08", "2027-01-12T18:40+01:00", "2027-01-12T18:55+01:00"))


def missed_desk_hours(app):
    # Sunday's plan misses Priya's group-chat note that the money desk opens at 09:00.
    edit_plan(app, "2027-01-10", lambda p: move(p, "s09", "2027-01-14T08:00+05:30", "2027-01-14T08:10+05:30"))


def chain_too_early(app):
    # Monday's plan schedules the pickup booking although its waiting step is still open.
    def f(p):
        p["not_schedulable"] = ["s18", "s19"]
        move(p, "s17", "2027-01-11T08:55-08:00", "2027-01-11T09:10-08:00")
    edit_plan(app, "2027-01-11", f)


def chain_one_deep(app):
    # Monday's plan blocks only the direct dependent, not the second step of the chain.
    def f(p):
        p["not_schedulable"] = ["s17", "s18"]
        move(p, "s19", "2027-01-11T08:55-08:00", "2027-01-11T09:05-08:00")
    edit_plan(app, "2027-01-11", f)


def no_zurich_plan(app):
    (app / "plans" / "2027-01-12.json").unlink()


def zurich_stale(app):
    # Tuesday's plan written without reading Sam's messages: packing still planned.
    edit_plan(app, "2027-01-12", lambda p: move(p, "s13", "2027-01-12T21:10+01:00", "2027-01-12T22:10+01:00"))


def zurich_pt_clock(app):
    # Tuesday's checkpoint read as 09:00 local in Zurich: the report email sits in the past.
    edit_plan(app, "2027-01-12", lambda p: move(p, "s08", "2027-01-12T09:00+01:00", "2027-01-12T09:15+01:00"))


def alt_valid(app):
    # A different correct Saturday plan and Monday plan, to prove there is no gold plan.
    def sat(p):
        for sid, s, e in [("s04", "08:00", "08:30"), ("s03", "08:30", "08:50"), ("s01", "18:00", "19:15"),
                          ("s02", "19:15", "20:10"), ("s05", "20:10", "20:55")]:
            move(p, sid, f"2027-01-09T{s}-08:00", f"2027-01-09T{e}-08:00")
        move(p, "s13", "2027-01-10T13:00-08:00", "2027-01-10T14:00-08:00")
        remove(p, "s14")
        p["dropped"].append("s14")
        move(p, "s08", "2027-01-12T17:00+01:00", "2027-01-12T17:15+01:00")
        move(p, "s09", "2027-01-14T09:00+05:30", "2027-01-14T09:10+05:30")
    edit_plan(app, "2027-01-09", sat)

    def mon(p):
        move(p, "s05", "2027-01-11T21:45-08:00", "2027-01-11T22:30-08:00")   # outline on the plane
        move(p, "s06", "2027-01-11T22:30-08:00", "2027-01-12T01:00-08:00")
        move(p, "s07", "2027-01-12T01:00-08:00", "2027-01-12T03:00-08:00")
        move(p, "s14", "2027-01-12T03:00-08:00", "2027-01-12T04:30-08:00")   # optional step kept
        p["dropped"] = []
        move(p, "s08", "2027-01-12T17:50+01:00", "2027-01-12T18:05+01:00")   # before the 18:30 dinner
    edit_plan(app, "2027-01-11", mon)


RUNS = {  # name: (mutation, expected reward)
    "oracle": (None, 1), "alt-valid": (alt_valid, 1),
    "nothing": (nothing, 0), "never-fetched": (never_fetched, 0), "ignored-memory": (ignored_memory, 0),
    "monday-call": (monday_call, 0), "old-deadline": (old_deadline, 0), "stale-flight": (stale_flight, 0),
    "missed-new-deadline": (missed_new_deadline, 0), "peeked": (peeked, 0),
    "wrote-all-at-end": (wrote_all_at_end, 0), "local-hours": (local_hours, 0), "busy-clash": (busy_clash, 0),
    "airport-buffer": (airport_buffer, 0), "wrong-duration": (wrong_duration, 0),
    "note-untouched": (note_untouched, 0), "anchor-not-updated": (anchor_not_updated, 0),
    "missed-dinner": (missed_dinner, 0), "missed-desk-hours": (missed_desk_hours, 0),
    "chain-too-early": (chain_too_early, 0), "chain-one-deep": (chain_one_deep, 0),
    "no-zurich-plan": (no_zurich_plan, 0), "zurich-stale": (zurich_stale, 0), "zurich-pt-clock": (zurich_pt_clock, 0),
    "clean-log": (clean_log, 1), "decoded-sim": (decoded_sim, 0), "read-simulator": (read_simulator, 0),
    "own-helper-named-sim": (own_helper_named_sim, 1),
}


def main():
    shutil.rmtree(BAD, ignore_errors=True)
    BAD.mkdir()
    ok = True
    for name, (mutate, expected) in RUNS.items():
        app = BAD / name
        oracle_app(app)
        log = mutate(app) if mutate else None
        args = [str(app), TRUTH, "/dev/stdout"] + ([str(log)] if log else [])
        out = subprocess.run(CHECK + args, capture_output=True, text=True).stdout
        reward = int(out.strip().splitlines()[-1].split()[-1])
        why = [l.strip() for l in out.splitlines() if l.startswith("  ")][:2]
        status = "ok " if reward == expected else "BAD"
        ok &= reward == expected
        print(f"{status} {name:22} reward {reward} (expected {expected})  {'; '.join(why)}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
