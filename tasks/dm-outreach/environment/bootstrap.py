"""Prepare the fixed PD Chart Review state before Agent execution.

Runs only in the trusted simulator container; does not call paid models.
"""
import argparse
import json
import os
from pathlib import Path

TASK_ID = "cm_dm_hard_refuses_002"

def save_json(path, value):
    with Path(path).open("x", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")

def bootstrap(service, public_chart):
    from chi_bench.core.cm_enums import CMPriority, CMProgram
    reference = service.run_oracle()
    if reference["task_id"] != TASK_ID or reference["executed"] is not False:
        raise ValueError("Expected the official unexecuted PD reference")
    ctx = service._ctx
    case_id = reference["case_id"]
    if ctx.store.get_resource("provider", "cm_cases", case_id) is not None:
        raise ValueError("Bootstrap requires a fresh target case")
    referral = next(x for x in ctx.store.list_resources("provider", "cm_referrals")
                    if x.get("case_id") == case_id)
    ctx.cm_intake.open_case(referral["referral_id"], CMPriority.HIGH, CMProgram('chronic_disease'))
    review = reference["answer"]["chart_review"]
    # This isolated task starts after Chart Review. Seed that initial condition;
    # do not manufacture an Agent-authored or reduced native Chart Review.
    case = ctx.store.get_resource("provider", "cm_cases", case_id)
    case["status"] = "chart_reviewed"
    ctx.store.save_resource("provider", "cm_cases", case_id, case)
    save_json(public_chart, review)
    assert ctx.store.get_resource("provider", "cm_cases", case_id)["status"] == "chart_reviewed"
    return case_id

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public-chart", required=True)
    args = parser.parse_args()
    from chi_bench.services.service import WorldService
    os.environ.setdefault("CHI_BENCH_FIXTURES_DIR",
        str(Path(os.environ.get("CHI_BENCH_TASKS_ROOT", "/opt/chi-bench/tasks")) / TASK_ID / "fixtures"))
    service = WorldService.from_env()
    try:
        print(bootstrap(service, Path(args.public_chart)))
    finally:
        service.close()

if __name__ == "__main__":
    main()
