"""Summarize the 5 Gemini trials: reward, wall-clock, tokens, verifier pass counts.
Run: python3 tasks/legacy-txlog-recovery/authoring/summarize_runs.py"""
import datetime
import glob
import json
import os
import re

JOB = os.path.join(os.path.dirname(__file__), "..", "artifacts", "legacy-txlog-recovery-gemini")


def ts(x):
    return datetime.datetime.fromisoformat(x.replace("Z", "+00:00"))


for d in sorted(glob.glob(os.path.join(JOB, "*/")), key=os.path.getmtime):
    r = json.load(open(os.path.join(d, "result.json")))
    reward_path = os.path.join(d, "verifier", "reward.txt")
    reward = open(reward_path).read().strip() if os.path.exists(reward_path) else "NA"
    wall = (ts(r["finished_at"]) - ts(r["started_at"])).total_seconds() if r.get("finished_at") else None
    ae = r.get("agent_execution") or {}
    agent_s = (ts(ae["finished_at"]) - ts(ae["started_at"])).total_seconds() if ae.get("finished_at") else None
    try:
        t = json.load(open(os.path.join(d, "agent", "trajectory.json")))
        fm = t.get("final_metrics", {})
        steps, ptok, ctok = fm.get("total_steps"), fm.get("total_prompt_tokens"), fm.get("total_completion_tokens")
    except Exception:
        steps = ptok = ctok = None
    out = open(os.path.join(d, "verifier", "test-stdout.txt")).read() if os.path.exists(
        os.path.join(d, "verifier", "test-stdout.txt")) else ""
    m = re.search(r"pending correct: (\d)/4; fresh correct: (\d+)/15", out)
    exc = "exception" if os.path.exists(os.path.join(d, "exception.txt")) else ""
    print(os.path.basename(d.rstrip("/")), "reward", reward, "wall_s", wall and round(wall), "agent_s",
          agent_s and round(agent_s), "steps", steps, "prompt_tok", ptok, "compl_tok", ctok,
          "pending/fresh", m.groups() if m else None, exc)
