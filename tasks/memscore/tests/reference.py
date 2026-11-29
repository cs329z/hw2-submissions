"""Independent reference implementation of the memscore spec (README.md).

It was used to build tests/expected/*.json. `bugs` re-enables planted bugs, which the data
generator uses to check that each bug changes the output where it should and nowhere else.
Planted bugs: lambda, average, skip, empty, order, tie, oporder, resurrect, missing, avoid,
alias, sameday, notask, add, norm, shared. Wrong fixes: norm_casews, norm_nopunct, norm_noart, order_numeric, order_filename,
tie_none. `compute_stats` is the reference for stats.py.
"""

import glob
import json
import os
import re
import string

END_OF_TIME = (9999, 12, 31)


def _load(path):
    with open(path) as handle:
        return json.load(handle)


def date_key(text):
    year, month, day = text.split("-")
    return (int(year), int(month), int(day))


def load_sessions(persona_dir):
    """Sessions in file-name order (what a stable sort starts from)."""
    sessions = []
    for path in sorted(glob.glob(os.path.join(persona_dir, "sessions", "session_*.json"))):
        raw = _load(path)
        number = int(re.search(r"session_(\d+)\.json$", os.path.basename(path)).group(1))
        sessions.append({"number": number, "date": raw["date"], "day": date_key(raw["date"]), "ops": raw["operations"]})
    return sessions


def replay_order(sessions, bugs=frozenset()):
    if "order_filename" in bugs:
        return list(sessions)
    if "order_numeric" in bugs:
        return sorted(sessions, key=lambda s: s["number"])
    date = (lambda s: s["date"]) if "order" in bugs else (lambda s: s["day"])
    if "tie_none" in bugs:
        return sorted(sessions, key=date)
    number = (lambda s: str(s["number"])) if "tie" in bugs else (lambda s: s["number"])
    return sorted(sessions, key=lambda s: (date(s), number(s)))


def apply_ops(state, ops, bugs=frozenset()):
    if "oporder" in bugs:
        ops = [op for kind in ("add", "update", "delete") for op in ops if op["op"] == kind]
    for op in ops:
        if op["op"] == "add":
            if "add" in bugs:
                state.setdefault(op["id"], op["text"])
            else:
                state[op["id"]] = op["text"]
        elif op["op"] == "update":
            if op["id"] in state or "resurrect" in bugs:
                state[op["id"]] = op["text"]
        elif op["op"] == "delete":
            state.pop(op["id"], None)


def states_by_date(ordered, days, bugs=frozenset(), memory=None):
    """State of each date: sessions dated strictly earlier (or on/before, with "sameday").

    `memory` is the starting memory; with "shared" it is the previous persona's memory.
    """
    pending = sorted(set(days))
    states = {}
    state = {} if memory is None else memory
    snap = (lambda: state) if "alias" in bugs else (lambda: dict(state))
    for session in ordered:
        while pending and (pending[0] < session["day"] if "sameday" in bugs else pending[0] <= session["day"]):
            states[pending.pop(0)] = snap()
        apply_ops(state, session["ops"], bugs)
    while pending:
        states[pending.pop(0)] = snap()
    return states


def state_at(persona_dir, day=END_OF_TIME, bugs=frozenset()):
    ordered = replay_order(load_sessions(persona_dir), bugs)
    return states_by_date(ordered, [day], bugs)[day]


def _norm(text, bugs):
    """SQuAD-style answer normalization: lower-case, drop punctuation and the articles a, an and
    the, collapse whitespace. The norm_* flags are partial normalizations (wrong fixes)."""
    if "norm" in bugs:
        return re.sub(" +", " ", text.strip()).lower()
    if "norm_casews" in bugs:
        return " ".join(text.split()).lower()
    text = text.lower()
    if "norm_nopunct" not in bugs:
        text = "".join(ch for ch in text if ch not in string.punctuation)
    if "norm_noart" not in bugs:
        text = re.sub(r"\b(a|an|the)\b", " ", text)
    return " ".join(text.split())


def is_current(state, criterion, bugs=frozenset()):
    current = state.get(criterion["item"])
    return current is not None and _norm(current, bugs) == _norm(criterion["value"], bugs)


def is_presence(state, criterion, bugs=frozenset()):
    if "avoid" in bugs and criterion.get("avoid"):
        return False
    return is_current(state, criterion, bugs)


def score_persona(persona_dir, bugs=frozenset(), memory=None):
    ordered = replay_order(load_sessions(persona_dir), bugs)
    raw = _load(os.path.join(persona_dir, "questions.json"))["questions"]
    if "empty" in bugs:
        questions = [q for q in raw if q.get("criteria") is not None]
    else:
        questions = [q for q in raw if q.get("criteria")]
    verdicts_all = _load(os.path.join(persona_dir, "judgments.json"))
    states = states_by_date(ordered, [date_key(q["date"]) for q in questions], bugs, memory)
    per_question, by_task = {}, {}
    for question in questions:
        state = states[date_key(question["date"])]
        v = verdicts_all.get(question["id"], {})
        presence = [c for c in question["criteria"] if is_presence(state, c, bugs)]
        forgetting = [c for c in question["criteria"] if not is_presence(state, c, bugs)]
        if "skip" in bugs and not presence:
            continue
        met_p = sum(1 for c in presence if v.get(c["id"]) is True)
        if "missing" in bugs:
            met_f = sum(1 for c in forgetting if v.get(c["id"]) is False)
        else:
            met_f = sum(1 for c in forgetting if v.get(c["id"]) is not True)
        mpa = met_p / len(presence) if presence else 0.0
        faa = met_f / len(forgetting) if forgetting else 1.0
        total = len(presence) + len(forgetting)
        lam = (len(presence) if "lambda" in bugs else len(forgetting)) / total  # ZeroDivisionError if no checks
        fama = max(0.0, mpa - lam * (1.0 - faa))
        per_question[question["id"]] = {"fama": fama, "n_presence": len(presence), "n_forgetting": len(forgetting)}
        by_task.setdefault(question["task"], []).append((fama, total))
    tasks = {}
    for task, rows in sorted(by_task.items()):
        if "average" in bugs:
            tasks[task] = 100.0 * sum(f * n for f, n in rows) / sum(n for _, n in rows)
        else:
            tasks[task] = 100.0 * sum(f for f, _ in rows) / len(rows)
    if "notask" in bugs:
        for task in ("remembering", "reasoning", "recommending"):
            tasks.setdefault(task, 0.0)
    return {"questions": per_question, "tasks": tasks}


def _personas(data_dir):
    for name in sorted(os.listdir(data_dir)):
        persona_dir = os.path.join(data_dir, name)
        if os.path.isfile(os.path.join(persona_dir, "questions.json")):
            yield name, persona_dir


def compute(data_dir, bugs=frozenset()):
    results = {}
    carried = {} if "shared" in bugs else None  # one memory for every persona, as with a mutable default
    for name, persona_dir in _personas(data_dir):
        results[name] = score_persona(persona_dir, bugs, carried)
    return results


def stats_persona(persona_dir, bugs=frozenset()):
    sessions = load_sessions(persona_dir)
    operations = {"add": 0, "update": 0, "delete": 0}
    for session in sessions:
        for op in session["ops"]:
            operations[op["op"]] += 1
    memory = {}
    for session in replay_order(sessions, bugs):
        apply_ops(memory, session["ops"], bugs)
    raw = _load(os.path.join(persona_dir, "questions.json"))["questions"]
    if "empty" in bugs:
        scored = [q for q in raw if q.get("criteria") is not None]
    else:
        scored = [q for q in raw if q.get("criteria")]
    tasks = {}
    for question in scored:
        tasks[question["task"]] = tasks.get(question["task"], 0) + 1
    return {"sessions": len(sessions), "operations": operations, "items": len(memory),
            "scored_questions": dict(sorted(tasks.items()))}


def compute_stats(data_dir, bugs=frozenset()):
    return {name: stats_persona(persona_dir, bugs) for name, persona_dir in _personas(data_dir)}
