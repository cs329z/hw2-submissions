"""One line per trial of a Harbor job: reward, wall-clock time, steps, tokens, and the verifier's counts.

Run from the repository root:  python3 tasks/payout-reconciliation/dev/summarize_runs.py <job folder> [...]
"""

import json
import sys
from datetime import datetime
from pathlib import Path


def seconds(start, end):
    parse = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
    return (parse(end) - parse(start)).total_seconds()


def summarize(trial):
    result = json.loads((trial / "result.json").read_text(encoding="utf-8"))
    reward = ((result.get("verifier_result") or {}).get("rewards") or {}).get("reward")
    agent = result.get("agent_result") or {}
    stdout = trial / "verifier" / "test-stdout.txt"
    counts = [line.strip() for line in stdout.read_text(encoding="utf-8").splitlines()
              if line.strip().startswith(("payouts:", "order issues:", "FAIL cannot"))] if stdout.exists() else []
    trajectory = trial / "agent" / "trajectory.json"
    steps = len(json.loads(trajectory.read_text(encoding="utf-8"))["steps"]) if trajectory.exists() else None
    return {"trial": trial.name, "reward": reward,
            "minutes": round(seconds(result["started_at"], result["finished_at"]) / 60, 1),
            "steps": steps, "prompt_tokens": agent.get("n_input_tokens"), "cached": agent.get("n_cache_tokens"),
            "output_tokens": agent.get("n_output_tokens"),
            "error": (result.get("exception_info") or {}).get("exception_type"), "verifier": counts}


def main():
    for job in map(Path, sys.argv[1:]):
        print(f"== {job}")
        for trial in sorted(p for p in job.iterdir() if p.is_dir() and "__" in p.name):
            print(json.dumps(summarize(trial)))


if __name__ == "__main__":
    main()
