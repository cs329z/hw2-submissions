"""Model-free functional checks. Synthetic dialogue stays in a temporary directory."""
import asyncio
import importlib.util
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

TASK = Path(__file__).resolve().parents[1]
os.environ["CHI_BENCH_TASK_ID"] = "cm_dm_hard_refuses_002"
os.environ["CHI_BENCH_FIXTURES_DIR"] = str(TASK / "fixtures")
os.environ["CHI_BENCH_CM_OUTREACH_ONLY"] = "1"
os.environ["CHI_BENCH_AGENT_ROLE"] = "cm"

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

async def check(service, chart_path, temp):
    from chi_bench.core.cm_models import CMOutreachSummaryInput
    from chi_bench.conversation.patient_simulator import PatientSimulator
    from chi_bench.mcp.cm_server import build_cm_mcp
    from chi_bench.server.app import create_unified_app
    from starlette.testclient import TestClient
    from chi_bench.verifier.judge.workspace_judge import WorkspaceJudge

    bootstrap = load("pd_bootstrap", TASK / "environment/bootstrap.py")
    verifier = load("pd_verifier", TASK / "tests/outreach.py")
    official = json.loads((TASK / "solution/reference.json").read_text())
    review = official["answer"]["chart_review"]
    case_id = bootstrap.bootstrap(service, chart_path)
    initial = service.export_state()
    assert json.loads(chart_path.read_text()) == review
    assert initial["cm_cases"][0]["status"] == "chart_reviewed"
    assert initial["cm_chart_reviews"] == []
    print("PASS: official Chart Review unchanged; chart_reviewed seed; no native review", flush=True)

    ctx = service._ctx
    mcp = build_cm_mcp(ctx=ctx)
    tools = {x.name for x in await mcp.list_tools()}
    required = {"cm_chart.get_chart_data", "cm_outreach.start_outreach_call",
                "cm_outreach.send_message", "cm_outreach.get_transcript", "cm_outreach.end_outreach_call"}
    assert required <= tools, tools
    assert not any(x in tools for x in ["cm_intake.open_case", "cm_chart.submit_chart_review",
                                        "cm_assessment.start_assessment", "cm_care_plan.create_draft"])
    try:
        await mcp.call_tool("cm_chart.submit_chart_review", {"case_id": case_id, "review": {}})
    except Exception:
        pass
    else:
        raise AssertionError("Unregistered upstream MCP write was not rejected")
    client = TestClient(create_unified_app(service))
    for route in ["intake/open_case", "chart/submit_chart_review", "assessment/start_assessment",
                  "care_plan/create_draft", "outreach/start_voice_outreach"]:
        assert client.post("/cm/" + route, json={}).status_code == 403, route
    assert client.post("/cm/chart/get_chart_data", json={"case_id": case_id}).status_code == 200
    print("PASS: allowed reads; upstream/downstream writes rejected through MCP and HTTP", flush=True)

    await mcp.call_tool("cm_outreach.start_outreach_call", {"case_id": case_id})
    session_id = service.export_state()["cm_conversation_sessions"][0]["session_id"]
    async def synthetic_response(*args, **kwargs):
        return SimpleNamespace(content="Synthetic offline reply; not an experiment.",
            stopped=False, token_usage=0, generation_time_seconds=0)
    with patch.object(PatientSimulator, "generate_response", synthetic_response):
        await mcp.call_tool("cm_outreach.send_message", {
            "session_id": session_id, "message": "Synthetic offline question."})
    await mcp.call_tool("cm_outreach.get_transcript", {"session_id": session_id})
    assert len(service.export_state()["cm_conversation_sessions"][0]["messages"]) == 2
    summary = CMOutreachSummaryInput(engagement_status="engaged", consent_obtained=False,
        key_takeaways=["Synthetic transport check only"], patient_concerns=[], next_steps=[])
    await mcp.call_tool("cm_outreach.end_outreach_call", {
        "session_id": session_id, "summary": summary.model_dump(mode="json")})
    evidence = service.export_state()
    assert evidence["cm_cases"][0]["status"] == "outreach_complete"
    assert not evidence["cm_chart_reviews"] and not evidence["cm_assessments"] and not evidence["cm_care_plans"]
    assert len(evidence["cm_conversation_sessions"][0]["messages"]) == 2
    print("PASS: real MCP start/send/transcript/end path; synthetic patient only", flush=True)

    expectations = json.loads((TASK / "tests/expectations.json").read_text())
    world = {k: service.store.list_resources("provider", k) for k in ["patients", "cm_referrals",
        "coverages", "conditions", "medication_requests", "observations", "encounters", "procedures", "allergies", "documents"]}
    instruction = (TASK / "instruction.md").read_text()
    for kind, data in [("live", evidence), ("oracle", official)]:
        built = verifier.build_input(expectations, data, kind, instruction, world, review)
        assert built.extra_workspace_files["fixed_chart_review.json"] == review
        assert {x["rubric_id"] for x in built.rubrics} == set(verifier.RUBRIC_IDS)
        assert set(built.agent_outputs) == {"outreach"}
        workspace = Path(temp) / kind
        workspace.mkdir()
        WorkspaceJudge(runner=object())._populate_workspace(built, workspace)
        assert json.loads((workspace / "fixed_chart_review.json").read_text()) == review
    print("PASS: live and static oracle Judge workspaces contain the identical full official review", flush=True)

if __name__ == "__main__":
    from chi_bench.services.service import WorldService
    with TemporaryDirectory(prefix="pd-offline-") as temp:
        os.environ["CHI_BENCH_RUNTIME_DIR"] = temp + "/runtime"
        os.environ["CHI_BENCH_WORKSPACE_ROOT"] = temp + "/workspaces"
        service = WorldService.from_env()
        try:
            asyncio.run(check(service, Path(temp) / "chart_review.json", temp))
        finally:
            service.close()
    print("OFFLINE CHECKS PASSED. No model inference or semantic scoring occurred.", flush=True)
