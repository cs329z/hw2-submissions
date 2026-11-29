#!/usr/bin/env python3
"""Cross-check preserved evaluation evidence without rewriting any run artifacts."""
import hashlib
import importlib.metadata
import json
from pathlib import Path

from freeze import snapshot, MANIFEST

TASK = Path(__file__).resolve().parents[1]


def read(path):
    return json.loads(path.read_text())


def main():
    frozen = read(MANIFEST)
    assert snapshot() == frozen, "evaluated inputs changed"
    fixed = frozen["settings"]
    oracle = TASK / "artifacts" / fixed["oracle_job"]
    final = TASK / "artifacts" / fixed["model_job"]
    assert read(oracle / "result.json")["finished_at"]
    assert read(final / "result.json")["finished_at"]
    oracle_trials = list(oracle.glob("*__*/result.json"))
    trials = list(final.glob("*__*/result.json"))
    assert len(oracle_trials) == 1 and len(trials) == fixed["n_attempts"]
    assert read(oracle_trials[0])["verifier_result"]["rewards"]["reward"] == 1
    oracle_runtime = read(oracle_trials[0].parent / "verifier/runtime.json")
    planned = oracle_runtime["planned_comparisons"]
    assert oracle_runtime["complete"] and oracle_runtime["mismatched_comparisons"] == 0
    task_digest = read(oracle_trials[0].parent / "lock.json")["task"]["digest"]
    config = read(final / "config.json")
    assert config["n_attempts"] == fixed["n_attempts"] and config["n_concurrent_trials"] == fixed["n_concurrent"]
    assert config["agents"][0]["import_path"] == fixed["agent_import_path"]
    assert config["agents"][0]["model_name"] == fixed["model"]
    rows, effective = [], []
    for path in sorted(trials, key=lambda p: read(p)["started_at"]):
        trial = path.parent
        result = read(path)
        assert read(trial / "lock.json")["task"]["digest"] == task_digest
        trajectory = read(trial / "agent/trajectory.json")
        raw = read(trial / "agent/mini-swe-agent.trajectory.json")
        reward = float((trial / "verifier/reward.txt").read_text())
        assert reward == result["verifier_result"]["rewards"]["reward"]
        checks = read(trial / "verifier/checks.json")
        assert reward == checks["reward"]
        assert trajectory["agent"]["version"] == "2.4.6"
        assert raw["info"]["config"]["model"]["model_name"] == fixed["model"]
        cfg = raw["info"]["config"]
        settings = {
            "model_name": cfg["model"]["model_name"],
            "model_kwargs": cfg["model"]["model_kwargs"],
            "agent_cost_limit": cfg["agent"].get("cost_limit"),
            "agent_step_limit": cfg["agent"].get("step_limit"),
            "environment_timeout": cfg["environment"].get("timeout"),
        }
        effective.append(settings)
        artifact = trial / "artifacts/app/candidate/values.yaml"
        digest = hashlib.sha256(artifact.read_bytes()).hexdigest() if artifact.exists() else None
        if checks.get("candidate_sha256") is not None:
            assert digest == checks["candidate_sha256"]
            assert artifact.read_bytes() == (trial / "verifier/candidate.yaml").read_bytes()
        runtime = read(trial / "verifier/runtime.json") if (trial / "verifier/runtime.json").exists() else {}
        if reward == 1:
            # Full reward needs every planned comparison completed and equal.
            assert runtime["complete"] and runtime["completed_comparisons"] == planned
            assert runtime["mismatched_comparisons"] == 0
        else:
            assert checks["status"] in ("candidate_failure", "setup_failure")
        rows.append({"trial": trial.name, "reward": reward,
                     "verifier_status": checks["status"], "verifier_stage": checks.get("stage"),
                     "completed_comparisons": runtime.get("completed_comparisons"),
                     "mismatched_comparisons": runtime.get("mismatched_comparisons"),
                     "exception_info": result["exception_info"], "candidate_sha256": digest})
    assert all(s == effective[0] for s in effective), "effective model settings differ"
    audit = {"frozen_identity": frozen["sha256"], "input_manifest_match": True,
             "harbor_locked_task_digest": task_digest,
             "harbor_version": importlib.metadata.version("harbor"),
             "planned_comparisons": planned,
             "oracle_trials": 1, "final_trials": len(trials), "effective_settings": effective[0],
             "setup_failures": [r["trial"] for r in rows if r["verifier_status"] == "setup_failure"],
             "trials_with_exceptions": [r["trial"] for r in rows if r["exception_info"]],
             "trials": rows, "notes": ["No run artifacts or rewards modified.",
                 "This audit checks evidence consistency; the verifier remains the outcome authority."]}
    (TASK / "dev/final-audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    print(json.dumps(audit, indent=2))


if __name__ == "__main__":
    main()
