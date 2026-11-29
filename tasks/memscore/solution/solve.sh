#!/bin/bash
set -euo pipefail

APP="${MEMSCORE_DIR:-/app/memscore}"

# The oracle is the legacy scorer's own source.
cat > "$APP/score.py" <<'PYEOF'
import argparse
import glob
import json
import os
import re
import string


def _d(text):
    a, b, c = (int(x) for x in text.split("-"))
    return (a, b, c)


def _load(path):
    with open(path) as handle:
        return json.load(handle)


def _sessions(folder):
    out = []
    for path in glob.glob(os.path.join(folder, "sessions", "session_*.json")):
        raw = _load(path)
        n = int(re.search(r"(\d+)\.json$", path).group(1))
        out.append((_d(raw["date"]), n, raw["operations"]))
    out.sort(key=lambda s: (s[0], s[1]))
    return out


def _apply(m, ops):
    for op in ops:
        k = op["op"]
        if k == "add":
            m[op["id"]] = op["text"]
        elif k == "update":
            if op["id"] in m:
                m[op["id"]] = op["text"]
        elif k == "delete":
            m.pop(op["id"], None)


def _at(sessions, day):
    m = {}
    for when, _, ops in sessions:
        if when < day:
            _apply(m, ops)
    return m


def _n(text):
    text = "".join(ch for ch in text.lower() if ch not in string.punctuation)
    text = re.sub(r"\b(a|an|the)\b", " ", text)
    return " ".join(text.split())


def _one(folder):
    sessions = _sessions(folder)
    questions = _load(os.path.join(folder, "questions.json"))["questions"]
    verdicts = _load(os.path.join(folder, "judgments.json"))
    rows, groups = {}, {}
    for q in questions:
        if not q["criteria"]:
            continue
        m = _at(sessions, _d(q["date"]))
        v = verdicts.get(q["id"], {})
        p = f = hp = hf = 0
        for c in q["criteria"]:
            cur = m.get(c["item"])
            yes = v.get(c["id"]) is True
            if cur is not None and _n(cur) == _n(c["value"]):
                p += 1
                hp += yes
            else:
                f += 1
                hf += not yes
        a = hp / p if p else 0.0
        b = hf / f if f else 1.0
        x = max(0.0, a - f / (p + f) * (1.0 - b))
        rows[q["id"]] = {"fama": x, "n_presence": p, "n_forgetting": f}
        groups.setdefault(q["task"], []).append(x)
    return {"questions": rows, "tasks": {t: 100.0 * sum(xs) / len(xs) for t, xs in sorted(groups.items())}}


def score_dir(data):
    results = {}
    for name in sorted(os.listdir(data)):
        folder = os.path.join(data, name)
        if os.path.isfile(os.path.join(folder, "questions.json")):
            results[name] = _one(folder)
    return results


def main():
    parser = argparse.ArgumentParser(prog="memscore-legacy")
    parser.add_argument("--data", required=True)
    parser.add_argument("--out", default="results.json")
    args = parser.parse_args()
    results = score_dir(args.data)
    with open(args.out, "w") as handle:
        json.dump(results, handle, indent=2, sort_keys=True)
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
PYEOF

# Inside the task environment, also check that the legacy service is reachable and agrees with
# the oracle on the sample data. Skipped when the client is absent (local validation).
if command -v memscore-legacy >/dev/null 2>&1; then
  tmp="$(mktemp -d)"
  memscore-legacy --data "$APP/data" --out "$tmp/legacy.json"
  (cd "$tmp" && python3 "$APP/score.py" --data "$APP/data" --out "$tmp/oracle.json")
  python3 -c "import json, sys; a, b = (json.load(open(p)) for p in sys.argv[1:]); sys.exit(0 if a == b else 'oracle and legacy service disagree')" "$tmp/legacy.json" "$tmp/oracle.json"
fi
