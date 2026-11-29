#!/usr/bin/env python3
"""Print a compact digest of one Harbor trial: how the agent ended and what the verifier saw.

  uv run python tasks/coredns-dnsmasq-migration/dev/trajectory_digest.py TRIAL_DIR [--commands]

Everything is read from the trial's recorded files. Nothing is modified.
"""
import json
import sys
from collections import Counter
from pathlib import Path


def read(path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def text(message):
    content = message.get("content")
    if isinstance(content, list):
        content = " ".join(str(part.get("text", "")) if isinstance(part, dict) else str(part) for part in content)
    return content or ""


def command(message):
    calls = message.get("tool_calls") or []
    if not calls:
        return None
    try:
        return json.loads(calls[0]["function"]["arguments"]).get("command", "")
    except (ValueError, KeyError, TypeError):
        return str(calls[0])


def main():
    trial = Path(sys.argv[1]).resolve()
    result = read(trial / "result.json")
    raw = read(trial / "agent/mini-swe-agent.trajectory.json")
    checks = read(trial / "verifier/checks.json")
    runtime = read(trial / "verifier/runtime.json")
    messages = raw.get("messages", [])
    commands = [c for c in (command(m) for m in messages if m.get("role") == "assistant") if c is not None]
    info = raw.get("info", {})
    probes = [c for c in commands if "probe.py" in c]
    print("trial            ", trial.name)
    print("reward           ", (result.get("verifier_result") or {}).get("rewards"))
    print("exception        ", (result.get("exception_info") or {}).get("exception_type"),
          "|", str((result.get("exception_info") or {}).get("exception_message"))[:200])
    print("agent exit status", info.get("exit_status"), "| submission:", str(info.get("submission"))[:120])
    print("model stats      ", info.get("model_stats"))
    print("agent phase      ", (result.get("agent_execution") or {}).get("started_at"), "->",
          (result.get("agent_execution") or {}).get("finished_at"))
    print("commands         ", len(commands), "| probe runs:", len(probes),
          "| edits of the candidate:", sum("/app/candidate/values.yaml" in c and (">" in c or "write" in c or "sed -i" in c) for c in commands))
    print("verifier         ", checks.get("status"), "|", checks.get("stage"), "|", str(checks.get("diagnostic"))[:500])
    if runtime:
        print("comparisons      ", runtime.get("completed_comparisons"), "of", runtime.get("planned_comparisons"),
              "completed;", runtime.get("mismatched_comparisons"), "differ")
        for group, data in runtime.get("classes", {}).items():
            if data["mismatches"]:
                print(f"   {group:26s} {data['mismatches']:4d} / {data['comparisons']}")
        # Group the differences by case and type, across transports and profiles.
        seen = Counter((m["case"], m["type"], ",".join(m["differs"])) for m in runtime.get("mismatches", []))
        shown = {}
        for m in runtime.get("mismatches", []):
            shown.setdefault((m["case"], m["type"]), m)
        print("distinct differing questions:", len(shown))
        for (case, kind), m in list(shown.items())[:60]:
            print(f"   {case} {kind}: {m['differs']}\n      legacy   {json.dumps(m['reference'])}\n      coredns  {json.dumps(m['candidate'])}")
    if "--commands" in sys.argv:
        for number, c in enumerate(commands, 1):
            print(f"--- {number}: {c[:600]}")
    else:
        print("last commands:")
        for number, c in list(enumerate(commands, 1))[-5:]:
            print(f"--- {number}: {c[:400]}")
        finals = [text(m) for m in messages if m.get("role") == "assistant" and text(m).strip()]
        if finals:
            print("last assistant text:", finals[-1][:800])


if __name__ == "__main__":
    main()
