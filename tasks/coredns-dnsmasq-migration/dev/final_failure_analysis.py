#!/usr/bin/env python3
"""Describe where each final attempt differed and what the agent had tested.

Reads saved artifacts only. Nothing is run again and no reward is changed.

For every trial of the canonical job it reports:

- the differing questions, and whether each belongs to the question set the
  two development pilots were graded with (commit PILOT_COMMIT) or to the 40
  questions added afterwards;
- from the agent's own commands and their outputs: whether it ever asked a
  name an upstream reports missing below the two `address=` domains, whether
  it ever asked the single label `test`, the size of the question file it
  generated, and how it ran that file: as one comparison run, or in batches
  (attempt 2 split 453 questions into files of 50, so no single run of it
  is larger than 50).

Step numbers are the `step_id` values of `agent/trajectory.json`, which start at 1.

Usage, from the repository root:
    uv run --locked python tasks/coredns-dnsmasq-migration/dev/final_failure_analysis.py
"""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

DEV = Path(__file__).resolve().parent
TASK = DEV.parent
ROOT = TASK.parent.parent
JOB = TASK / "artifacts" / "coredns-dnsmasq-migration-gemini"
PILOT_COMMIT = "31b0a5b8e49fc7734b92c691413c82b314530384"
CASES = "tasks/coredns-dnsmasq-migration/tests/cases.py"

BELOW_ADDRESS = re.compile(
    r"missing-[\w@-]*\.(?:[\w-]+\.)*(portal\.corp\.example\.test|telemetry\.example\.net)", re.I
)
MISSING = re.compile(r"missing-[\w@.-]+", re.I)
SINGLE_TEST = re.compile(r"""(?<![\w.@-])["'(\s]test\.?["',)\s]+["']?(A|AAAA)\b|^\s*["']test\.?["'],?\s*$""", re.M)
SUMMARY = re.compile(r"(\d+) questions over (UDP|TCP), profile (\d): (\d+) equal, (\d+) differ")
RCODE_REWRITE = re.compile(r"rewrite[^\n]*rcode", re.I)
GENERATED = re.compile(
    r"(?:Generated|Wrote|Total (?:test )?questions generated:?)\s*(\d+)(?: questions)?", re.I)
BATCHED = re.compile(r"chunk|batch", re.I)


def module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def question_sets() -> tuple[set, set]:
    text = subprocess.run(
        ["git", "-C", str(ROOT), "show", f"{PILOT_COMMIT}:{CASES}"],
        check=True, capture_output=True, text=True,
    ).stdout
    with tempfile.TemporaryDirectory() as folder:
        old_path = Path(folder) / "cases.py"
        old_path.write_text(text)
        old = module(old_path, "pilot_cases")
    new = module(TASK / "tests" / "cases.py", "frozen_cases")
    key = lambda case: (case[0].lower(), case[1])
    return {key(c) for c in old.CASES}, {key(c) for c in new.CASES}


def commands_and_outputs(trial: Path):
    steps = json.loads((trial / "agent" / "trajectory.json").read_text())["steps"]
    for position, step in enumerate(steps):
        number = step.get("step_id", position + 1)
        command = []
        for call in step.get("tool_calls") or []:
            arguments = call.get("arguments") or {}
            if isinstance(arguments, str):
                try:
                    arguments = json.loads(arguments)
                except ValueError:
                    arguments = {"command": arguments}
            command.append(str(arguments.get("command", "")))
        output = []
        for result in (step.get("observation") or {}).get("results", []):
            content = result.get("content", "")
            try:
                content = json.loads(content).get("output", content)
            except (ValueError, AttributeError):
                pass
            output.append(str(content))
        yield number, "\n".join(command), "\n".join(output)


def analyze(trial: Path, pilot_questions: set, frozen_questions: set) -> dict:
    runtime = json.loads((trial / "verifier" / "runtime.json").read_text())
    reward = (trial / "verifier" / "reward.txt").read_text().strip()
    differing: dict[tuple, dict] = {}
    for mismatch in runtime["mismatches"]:
        key = (mismatch["case"].lower(), mismatch["type"])
        entry = differing.setdefault(key, {
            "question": f"{mismatch['case']} {mismatch['type']}",
            "class": mismatch["class"],
            "legacy": mismatch["reference"],
            "coredns": mismatch["candidate"],
            "comparisons": 0,
            "in_pilot_question_set": key in pilot_questions,
            "added_after_pilots": key in frozen_questions - pilot_questions,
        })
        entry["comparisons"] += 1

    asked_below_address, asked_single_test, missing_names, runs = [], [], set(), []
    rcode_rewrite_steps, generated, batched = [], [], []
    for number, command, output in commands_and_outputs(trial):
        if BELOW_ADDRESS.search(command):
            asked_below_address.append(number)
        if SINGLE_TEST.search(command):
            asked_single_test.append(number)
        if RCODE_REWRITE.search(command):
            rcode_rewrite_steps.append(number)
        missing_names.update(m.group(0).lower() for m in MISSING.finditer(command))
        for found in GENERATED.finditer(output):
            generated.append({"step": number, "questions": int(found.group(1))})
        if BATCHED.search(command) and "probe.py" in command:
            lines = [line for line in output.strip().splitlines() if line.strip()]
            batched.append({"step": number, "last_output_line": lines[-1][:120] if lines else ""})
        for found in SUMMARY.finditer(output):
            runs.append({"step": number, "questions": int(found.group(1)),
                         "equal": int(found.group(4)), "differ": int(found.group(5))})
    largest = max((r["questions"] for r in runs), default=0)
    largest_runs = [r for r in runs if r["questions"] == largest]
    largest_file = max((g["questions"] for g in generated), default=0)
    return {
        "trial": trial.name,
        "reward": reward,
        "mismatched_comparisons": runtime["mismatched_comparisons"],
        "differing_questions": sorted(differing.values(), key=lambda e: e["question"]),
        "differing_comparisons_in_pilot_question_set": sum(
            e["comparisons"] for e in differing.values() if e["in_pilot_question_set"]),
        "differing_comparisons_in_questions_added_after_pilots": sum(
            e["comparisons"] for e in differing.values() if e["added_after_pilots"]),
        "agent_own_testing": {
            "steps_asking_a_missing_name_below_portal_or_telemetry": asked_below_address,
            "steps_asking_single_label_test": asked_single_test,
            "steps_writing_a_response_code_rewrite": rcode_rewrite_steps,
            "missing_names_in_commands": sorted(missing_names),
            "own_suite_questions": max(largest, largest_file),
            "own_suite_run_in_batches": largest_file > largest,
            "generated_question_files": generated,
            "batched_probe_steps": batched,
            "probe_runs_with_summary": len(runs),
            "largest_single_run_questions": largest,
            "largest_single_run_first": largest_runs[0] if largest_runs else None,
            "largest_single_run_last": largest_runs[-1] if largest_runs else None,
        },
    }


def main() -> int:
    pilot_questions, frozen_questions = question_sets()
    order = json.loads((DEV / "final-summary.json").read_text())["attempts"]
    trials = [analyze(JOB / a["trial"], pilot_questions, frozen_questions) for a in order]
    report = {
        "source": "saved artifacts of artifacts/coredns-dnsmasq-migration-gemini; nothing re-run",
        "step_numbers": "step_id of agent/trajectory.json, starting at 1",
        "pilot_question_set": {"commit": PILOT_COMMIT, "questions": len(pilot_questions)},
        "frozen_question_set": {"questions": len(frozen_questions),
                                "added_after_pilots": len(frozen_questions - pilot_questions)},
        "trials": trials,
        "trials_with_no_difference_in_pilot_question_set": sum(
            1 for t in trials if t["differing_comparisons_in_pilot_question_set"] == 0),
        "note": ("A trial with no difference in the pilot question set would not have been "
                 "told apart from a correct release by the suite the pilots were graded with. "
                 "This is a reading of saved observations, not a second grading."),
    }
    (DEV / "final-failure-analysis.json").write_text(json.dumps(report, indent=2) + "\n")
    for t in trials:
        own = t["agent_own_testing"]
        print(f"{t['trial'][-7:]} reward {t['reward']} | differ {t['mismatched_comparisons']}"
              f" | in pilot set {t['differing_comparisons_in_pilot_question_set']}"
              f" | in added {t['differing_comparisons_in_questions_added_after_pilots']}"
              f" | asked missing below address domain: {len(own['steps_asking_a_missing_name_below_portal_or_telemetry'])} steps"
              f" | asked single 'test': {len(own['steps_asking_single_label_test'])} steps"
              f" | own suite {own['own_suite_questions']} q"
              f"{' in batches' if own['own_suite_run_in_batches'] else ''},"
              f" largest single run last {own['largest_single_run_last']}")
    print("trials with no difference in the pilot question set:",
          report["trials_with_no_difference_in_pilot_question_set"], "of", len(trials))
    return 0


if __name__ == "__main__":
    sys.exit(main())
