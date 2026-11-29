"""PD Outreach two-check verifier; initialization lives in environment/bootstrap.py."""
import argparse
from copy import deepcopy
from dataclasses import replace
import json
import os
from pathlib import Path

TASK_ID = "cm_dm_hard_refuses_002"
RUBRIC_ID = "cm.outreach.quality"
READINESS_RUBRIC_ID = "cm.outreach.downstream_readiness"
RUBRIC_IDS = (RUBRIC_ID, READINESS_RUBRIC_ID)

class SubmissionError(ValueError):
    """The live Agent did not provide the required Outreach submission."""

def reject_submission(output, reason, evidence):
    if any((output / name).exists() for name in ("reward.txt", "reward.json", "scorecard.json", "verdicts.json", "judge_workspace", "judge_debug")):
        raise FileExistsError("Refusing to overwrite evaluation output")
    output.mkdir(parents=True, exist_ok=True)
    save_json(output / "scorecard.json", {"evidence_kind": "actual_patient_session",
        "reward": 0, "submission_complete": False, "reason": reason,
        "semantic_judgment": None})
    save_json(output / "exported_state.json", evidence)
    (output / "reward.txt").write_text("0\n")

def read_json(path):
    return json.loads(Path(path).read_text())

def save_json(path, value):
    with Path(path).open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")

def build_input(expectations, evidence, kind, instruction, world, fixed_chart_review):
    from chi_bench.verifier.judge.cm_adapter import CmJudgeAdapter
    from chi_bench.verifier.judge.types import JudgeInput
    selected = [x for x in expectations["evidence_rubric_items"] if x["rubric_id"] in RUBRIC_IDS]
    if len(selected) != len(RUBRIC_IDS) or {x["rubric_id"] for x in selected} != set(RUBRIC_IDS):
        raise ValueError("The original Outreach and local downstream-readiness rubrics are required")
    case_id = expectations["target_case_id"]
    if not isinstance(fixed_chart_review, dict) or not fixed_chart_review:
        raise ValueError("The complete fixed official Chart Review is required")

    def with_fixed_input(built):
        # Preserve the entire official object; this is input, not Agent output.
        canonical = deepcopy(built.canonical_case_record)
        canonical.setdefault("workspace_files", {})["fixed_chart_review"] = "fixed_chart_review.json"
        return replace(built, canonical_case_record=canonical,
            extra_workspace_files={**built.extra_workspace_files,
                                   "fixed_chart_review.json": deepcopy(fixed_chart_review)})
    if kind == "oracle":
        if (evidence.get("task_id") != TASK_ID
            or evidence.get("reference_mode") != "static_answer"
            or evidence.get("executed") is not False):
            raise ValueError("Invalid static reference")
        outreach = evidence["answer"]["outreach"]
        dialogue = outreach["ideal_dialogue"]
        if not dialogue or any(not x.get("speaker") or not x.get("message") for x in dialogue):
            raise ValueError("Missing authored dialogue")
        # Preserve authored provenance; never fabricate a live session or native record.
        rubrics = deepcopy(selected)
        for rubric in rubrics:
            rubric.setdefault("relevant_agent_output_file", "agent_outputs/stage_outreach.json")
        from chi_bench.verifier.judge.cm_adapter import _chart_slice, _handbook_workspace_files
        extra = {"task_instruction.md": instruction,
                 "chart_slice.json": _chart_slice(world, case_id, expectations["target_patient_id"])}
        extra.update(_handbook_workspace_files(expectations))
        return with_fixed_input(JudgeInput(
            case_identifier=case_id, rubrics=tuple(rubrics),
            canonical_case_record={"task_id": TASK_ID, "evidence_kind": "authored_static_reference",
                "observed": False, "included_stages": ["cm_outreach"],
                "rubric_inventory": [{"rubric_id": rid, "stage": "cm_outreach"} for rid in RUBRIC_IDS]},
            policy_paths=(), agent_outputs={"outreach": {
                "evidence_kind": "authored_static_reference", "observed": False,
                "conversation_transcript": "\n".join(x["speaker"] + ": " + x["message"] for x in dialogue),
                "authored_consent": outreach["consent"], "authored_boundaries": outreach["boundaries"]}},
            audit_logs=(), domain="cm", contract="cm_v4", extra_workspace_files=extra))
    if kind != "live":
        raise ValueError("Unknown evidence source")
    cases = [x for x in evidence.get("cm_cases", []) if x.get("case_id") == case_id]
    records = [x for x in evidence.get("cm_outreach_records", []) if x.get("case_id") == case_id]
    sessions = [x for x in evidence.get("cm_conversation_sessions", []) if x.get("case_id") == case_id]
    if len(cases) != 1 or cases[0]["status"] != "outreach_complete" or not records:
        raise SubmissionError("Live Outreach must end with its native record at outreach_complete")
    if not sessions or not any(x.get("messages") or x.get("transcript") for x in sessions):
        raise SubmissionError("Actual saved patient transcript is required")
    if any(x.get("case_id") == case_id for key in ("cm_assessments", "cm_care_plans")
           for x in evidence.get(key, [])):
        raise SubmissionError("Downstream stages are outside this task")
    view = deepcopy(expectations)
    view.update(evidence_rubric_items=deepcopy(selected), included_stages=["cm_outreach"],
                expected_target_status="outreach_complete", expected_final_status="outreach_complete",
                required_audit_actions=["end_outreach_call"], expected_audit_actions=["end_outreach_call"],
                stage_ground_truth=[], cm_reference={})
    built = CmJudgeAdapter(view, evidence, world=world, instruction_text=instruction).build()
    outreach = built.agent_outputs["outreach"]
    lines = []
    for session in sessions:
        turns = session.get("messages") or session.get("transcript")
        if not isinstance(turns, list):
            raise SubmissionError("Native session messages must be a list")
        for turn in turns:
            if turn.get("role") not in ("care_manager", "patient") or not turn.get("content"):
                raise SubmissionError("Malformed native message")
            lines.append(turn["role"] + ": " + turn["content"])
    outreach["conversation_transcript"] = "\n".join(lines)
    return with_fixed_input(replace(built, agent_outputs={"outreach": outreach},
        canonical_case_record={**built.canonical_case_record, "evidence_kind": "actual_patient_session"}))

def evaluate(judge_input, output, runner=None):
    from chi_bench.verifier.judge.workspace_judge import WorkspaceJudge
    if any((output / name).exists() for name in ("reward.txt", "reward.json", "scorecard.json", "verdicts.json", "judge_workspace", "judge_debug")):
        raise FileExistsError("Refusing to overwrite evaluation output")
    if runner is None:
        if os.environ.get("CHI_BENCH_OUTREACH_ALLOW_JUDGE") != "1":
            raise RuntimeError("Paid Judge is disabled; explicit budget authorization is required")
        if os.environ.get("CHI_BENCH_JUDGE_MODEL", "claude-sonnet-5") != "claude-sonnet-5":
            raise ValueError("This task is fixed to Sonnet 5")
        from chi_bench.verifier.judge.claude_runner import ClaudeAgentRunner
        runner = ClaudeAgentRunner(model="claude-sonnet-5", max_retries=1,
                                  timeout_seconds=900, debug_dir=output / "judge_debug")
    output.mkdir(parents=True, exist_ok=True)
    result = WorkspaceJudge(runner, num_votes=1).judge(
        judge_input, workspace_dir=output / "judge_workspace")
    save_json(output / "verdicts.json", {
        "rubric_verdicts": {rid: {"pass": v.passed, "explanation": v.explanation,
            "evidence_refs": list(v.evidence_refs)} for rid, v in result.verdicts.items()},
        "session_metadata": result.session_metadata})
    if (result.judge_unavailable_reason or result.degraded_rubric_ids
        or set(result.verdicts) != set(RUBRIC_IDS)):
        raise RuntimeError("Judge unavailable or incomplete; this is not a scored Agent failure")
    checks = {rid: result.verdicts[rid].passed for rid in RUBRIC_IDS}
    score = int(all(checks.values()))
    save_json(output / "scorecard.json", {"evidence_kind":
        judge_input.canonical_case_record["evidence_kind"],
        "checks": checks, "reward": score})
    (output / "reward.txt").write_text(str(score) + "\n")
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["verify"])
    parser.add_argument("--kind", choices=["oracle", "live"])
    parser.add_argument("--input")
    parser.add_argument("--expectations")
    parser.add_argument("--instruction")
    parser.add_argument("--fixed-chart", required=True)
    parser.add_argument("--output")
    args = parser.parse_args()
    from chi_bench.services.service import WorldService
    os.environ.setdefault("CHI_BENCH_FIXTURES_DIR",
        str(Path(os.environ.get("CHI_BENCH_TASKS_ROOT", "/opt/chi-bench/tasks")) / TASK_ID / "fixtures"))
    service = WorldService.from_env()
    try:
        expectations = read_json(args.expectations)
        evidence = read_json(args.input) if args.kind == "oracle" else service.export_state()
        world = {key: service.store.list_resources("provider", key) for key in (
            "patients", "cm_referrals", "coverages", "conditions", "medication_requests",
            "observations", "encounters", "procedures", "allergies", "documents")}
        output = Path(args.output)
        try:
            judge_input = build_input(expectations, evidence, args.kind,
                                     Path(args.instruction).read_text(), world, read_json(args.fixed_chart))
        except SubmissionError as exc:
            reject_submission(output, str(exc), evidence)
            return
        try:
            evaluate(judge_input, output)
        finally:
            if args.kind == "live" and output.is_dir() and not (output / "exported_state.json").exists():
                save_json(output / "exported_state.json", evidence)

    finally:
        service.close()

if __name__ == "__main__":
    main()
