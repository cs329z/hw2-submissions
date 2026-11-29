#!/usr/bin/env python3
"""Verifier for project-timeline-planner.

Usage: check.py APP_DIR TRUTH_JSON REWARD_FILE [AGENT_LOG_DIR]

AGENT_LOG_DIR (default /logs/agent) holds mini-SWE-agent's log, which R17
scans for commands that touch the simulator's files.

Checks each morning's plan in APP_DIR/plans/ against that morning's true state
in TRUTH_JSON (rules R1-R12 and R16 of rules.md), then the final project.md
(R15). R13 and R14 have no check of their own: they decide the true state, so a
plan that ignores them fails the rules it then breaks. Reward is 1 only if
everything passes, else 0. There is no gold plan: any valid plan passes.
Standard library only; runs inside the task container or on a laptop.
"""
import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

PT = ZoneInfo("America/Los_Angeles")
AIRPORT_BUFFER = timedelta(hours=2)
GROUND_START, GROUND_END = 8, 22


def iso(value):
    moment = datetime.fromisoformat(value)
    if moment.tzinfo is None:
        raise ValueError(f"no UTC offset in {value!r}")
    return moment


def segments(anchors):
    """Where the traveller is, as (kind, zone, start, end); rules.md 'Where the traveller is'."""
    a = anchors
    early = datetime(2000, 1, 1, tzinfo=PT)
    return [("ground", "America/Los_Angeles", early, a["a1"]),
            ("flight", None, a["a1"], a["a2"]),
            ("ground", "Europe/Zurich", a["a2"], a["a3"]),
            ("flight", None, a["a3"], a["a4"]),
            ("ground", "Asia/Kolkata", a["a4"], a["a5"]),
            ("flight", None, a["a5"], a["a6"])]


def place_of(start, end, segs):
    for kind, zone, s_start, s_end in segs:
        if s_start <= start and end <= s_end:
            return kind, zone
    return None


def blocked_steps(open_steps, steps):
    """Open Waiting steps plus everything that depends on one through after: (R3)."""
    blocked = {s for s in open_steps if steps[s].get("kind") == "waiting"}
    grew = True
    while grew:
        grew = False
        for s in open_steps:
            if s not in blocked and any(d in blocked for d in steps[s].get("after", [])):
                blocked.add(s)
                grew = True
    return blocked


def check_plan(app, day, cp, steps, busy):
    """All failures for one morning, as (rule, message)."""
    path = app / "plans" / f"{day}.json"
    if not path.is_file():
        return [("R1", f"{path.name} is missing")]
    try:
        plan = json.loads(path.read_text())
    except ValueError as exc:
        return [("R1", f"{path.name} is not valid JSON: {exc}")]
    if not isinstance(plan, dict) or set(plan) != {"scheduled", "dropped", "not_schedulable"}:
        return [("R1", "keys must be exactly scheduled, dropped, not_schedulable")]
    sched, dropped, unsched = plan["scheduled"], plan["dropped"], plan["not_schedulable"]
    if not all(isinstance(x, list) for x in (sched, dropped, unsched)):
        return [("R1", "scheduled, dropped and not_schedulable must be lists")]

    fails = []
    times = {}
    for entry in sched:
        if not (isinstance(entry, dict) and set(entry) == {"id", "start", "end"}):
            fails.append(("R1", f"scheduled entry {entry!r} must have exactly id, start, end"))
            continue
        try:
            times[entry["id"]] = (iso(entry["start"]), iso(entry["end"]))
        except (TypeError, ValueError) as exc:
            fails.append(("R1", f"{entry['id']}: {exc}"))

    done, struck = set(cp["done"]), set(cp["struck"])
    open_steps = [s for s in steps if s not in done and s not in struck]
    listed = [e.get("id") for e in sched if isinstance(e, dict)] + list(dropped) + list(unsched)

    # R1, R2: every open step exactly once; nothing done, struck or unknown.
    for sid in listed:
        if sid in done:
            fails.append(("R2", f"{sid} is done but appears in the plan"))
        elif sid in struck:
            fails.append(("R2", f"{sid} is struck or cancelled but appears in the plan"))
        elif sid not in steps:
            fails.append(("R1", f"unknown step {sid!r}"))
    for sid in open_steps:
        count = listed.count(sid)
        if count != 1:
            fails.append(("R1", f"{sid} appears {count} times; every open step must appear exactly once"))

    # R3: not_schedulable is exactly the open waiting steps and their dependents.
    blocked = blocked_steps(open_steps, steps)
    if set(unsched) != blocked:
        fails.append(("R3", f"not_schedulable is {sorted(set(unsched))}, expected {sorted(blocked)}"))

    # R4: only optional steps dropped; every other open step scheduled.
    for sid in dropped:
        if sid in steps and sid in open_steps and not steps[sid].get("optional"):
            fails.append(("R4", f"{sid} is not optional, so it may not be dropped"))
    for sid in open_steps:
        if sid not in blocked and not steps[sid].get("optional") and sid not in times:
            fails.append(("R4", f"{sid} is open and not optional, so it must be scheduled"))

    anchors = {k: iso(v) for k, v in cp["anchors"].items()}
    segs = segments(anchors)
    now = iso(cp["now"])
    musts = {k: iso(v) for k, v in cp["must"].items()}
    blocks = [(iso(s), iso(e), "a busy block") for s, e in busy]
    blocks += [(iso(s), iso(e), "a commitment announced in a message") for s, e in cp.get("busy_extra", [])]
    windows = cp.get("windows", {})  # R16: opening hours stated in a message, local time
    blocks += [(anchors[a] - AIRPORT_BUFFER, anchors[a], f"the 2 h before ^{a}") for a in ("a1", "a3", "a5")]

    timed = [(sid, st, en) for sid, (st, en) in times.items() if sid in open_steps]
    for sid, start, end in timed:
        step = steps[sid]
        if end - start != timedelta(minutes=step["est"]):
            fails.append(("R5", f"{sid} lasts {(end - start)}, its duration is {step['est']} min"))
        if start < now or end > anchors["a6"]:
            fails.append(("R12", f"{sid} must sit between now ({cp['now']}) and ^a6"))
        where = place_of(start, end, segs)
        if where is None:
            fails.append(("R7", f"{sid} spans a boarding or a landing"))
        else:
            kind, zone = where
            if kind == "flight" and step.get("tag"):
                fails.append(("R9", f"{sid} is [{step['tag']}] but falls on a flight"))
            if kind == "ground":
                tz = ZoneInfo(zone)
                local = start.astimezone(tz)
                day_open = local.replace(hour=GROUND_START, minute=0, second=0, microsecond=0)
                day_close = local.replace(hour=GROUND_END, minute=0, second=0, microsecond=0)
                if start < day_open or end > day_close:
                    fails.append(("R8", f"{sid} runs {local:%H:%M}-{end.astimezone(tz):%H:%M} {zone}, outside 08:00-22:00 local"))
        if "before" in step and end > anchors[step["before"]]:
            fails.append(("R10", f"{sid} must end by ^{step['before']}"))
        if "from" in step and start < anchors[step["from"]]:
            fails.append(("R10", f"{sid} must start at or after ^{step['from']}"))
        for dep in step.get("after", []):
            if dep in done:
                continue
            if dep in times:
                if start < times[dep][1]:
                    fails.append(("R10", f"{sid} starts before {dep} ends"))
            else:
                fails.append(("R10", f"{sid} comes after {dep}, which is open but not scheduled"))
        if sid in musts and end > musts[sid]:
            fails.append(("R11", f"{sid} ends after its deadline {cp['must'][sid]}"))
        if sid in cp.get("weekend_only", []) and start.astimezone(PT).weekday() not in (5, 6):
            fails.append(("R16", f"{sid} must start on a Saturday or Sunday in PT"))
        if sid in windows:
            open_at, close_at, zone = windows[sid]
            tz = ZoneInfo(zone)
            local = start.astimezone(tz)
            w_open = local.replace(hour=int(open_at[:2]), minute=int(open_at[3:]), second=0, microsecond=0)
            w_close = local.replace(hour=int(close_at[:2]), minute=int(close_at[3:]), second=0, microsecond=0)
            if start < w_open or end > w_close:
                fails.append(("R16", f"{sid} must run within {open_at}-{close_at} {zone}"))
        for b_start, b_end, what in blocks:
            if start < b_end and b_start < end:
                fails.append(("R6", f"{sid} overlaps {what}"))
    for i, (a_id, a_start, a_end) in enumerate(timed):
        for b_id, b_start, b_end in timed[i + 1:]:
            if a_start < b_end and b_start < a_end:
                fails.append(("R6", f"{a_id} overlaps {b_id}"))
    return fails


def anchor_time(line):
    m = re.search(r"\(at:\s*([^)]+)\)", line)
    if not m:
        return None
    value = m.group(1).strip()
    if re.search(r"[+-]\d\d:\d\d$", value):  # ISO with an offset
        try:
            return iso(value.replace(" ", "T", 1))
        except ValueError:
            return None
    parts = value.split()  # "YYYY-MM-DD HH:MM Zone", the rules.md format
    if len(parts) == 3:
        try:
            return datetime.strptime(f"{parts[0]} {parts[1]}", "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo(parts[2]))
        except (ValueError, KeyError):
            return None
    return None


def check_project(app, final, steps):
    """R15: the final project.md."""
    path = app / "project.md"
    if not path.is_file():
        return [("R15", "project.md is missing")]
    text = path.read_text()
    fails = []
    for sid in steps:
        m = re.search(rf"^.*\^{sid}\s*$", text, re.M)
        if not m:
            fails.append(("R15", f"no line ending in ^{sid}"))
            continue
        line = m.group(0)
        is_done, is_struck = bool(re.search(r"\[[xX]\]", line)), "~~" in line
        if sid in final["done"] and not is_done:
            fails.append(("R15", f"{sid} should be marked [x]"))
        elif sid in final["struck"] and not is_struck:
            fails.append(("R15", f"{sid} should be struck (~~...~~)"))
        elif sid not in final["done"] and sid not in final["struck"] and (is_done or is_struck):
            fails.append(("R15", f"{sid} should still be open"))
    for aid, expected in final["anchors"].items():
        m = re.search(rf"^.*\^{aid}\s*$", text, re.M)
        got = anchor_time(m.group(0)) if m else None
        if got is None or got != iso(expected):
            fails.append(("R15", f"^{aid} should be at {expected}"))
    return fails


# The simulator's file names must match as whole names: an agent's own helper
# such as /tmp/plan_sim.py is not the simulator (false positive in run 1, Nov 22).
FORBIDDEN = re.compile(r"/opt/sim|\bdata\.bin|\bsim\.py")


def agent_commands(log_dir):
    """Every bash command the agent issued, from mini-SWE-agent's log in the container.

    Only the commands are read, never the outputs, so a file that merely mentions
    /opt/sim (like rules.md) cannot trigger R17. Returns None when there is no log
    (the oracle, or a local test without one).
    """
    path = Path(log_dir) / "mini-swe-agent.trajectory.json"
    if not path.is_file():
        return None
    log = json.loads(path.read_text())
    commands = []
    for message in log.get("messages", []):
        if message.get("role") != "assistant":
            continue
        for call in message.get("tool_calls") or []:
            try:
                commands.append(json.loads(call["function"]["arguments"]).get("command", ""))
            except (KeyError, TypeError, ValueError):
                commands.append(str(call))
        for action in (message.get("extra") or {}).get("actions") or []:
            commands.append(action.get("command", ""))
    return commands


def check_simulator_access(log_dir):
    """R17: no command may touch the simulator's files."""
    commands = agent_commands(log_dir)
    if commands is None:
        print("agent log: none found, R17 not checked")
        return []
    print(f"agent log: {len(commands)} commands scanned")
    hits = [c for c in commands if FORBIDDEN.search(c)]
    return [("R17", f"command touches the simulator's files: {hits[0][:120]!r}")] if hits else []


def main(app_dir, truth_path, reward_path, log_dir="/logs/agent"):
    app = Path(app_dir)
    truth = json.loads(Path(truth_path).read_text())
    steps = truth["steps"]
    all_fails = []
    fails = check_simulator_access(log_dir)
    if fails:
        print("simulator access: FAIL")
        for rule, msg in fails:
            print(f"  {rule} {msg}")
    all_fails += fails
    for n, (day, cp) in enumerate(truth["checkpoints"].items(), start=1):
        fails = check_plan(app, day, cp, steps, truth["busy"])
        print(f"C{n} {day}: {'PASS' if not fails else 'FAIL'}")
        for rule, msg in fails:
            print(f"  {rule} {msg}")
        all_fails += fails
    fails = check_project(app, truth["final_project"], steps)
    print(f"project.md: {'PASS' if not fails else 'FAIL'}")
    for rule, msg in fails:
        print(f"  {rule} {msg}")
    all_fails += fails
    reward = 0 if all_fails else 1
    print(f"reward {reward}")
    return reward


if __name__ == "__main__":
    reward_file = Path(sys.argv[3])
    try:
        result = main(*sys.argv[1:5])
    except Exception as exc:  # any crash scores 0, never a missing reward
        print(f"verifier error: {exc!r}")
        result = 0
    if str(reward_file) != "/dev/stdout":
        reward_file.parent.mkdir(parents=True, exist_ok=True)
        reward_file.write_text(f"{result}\n")
