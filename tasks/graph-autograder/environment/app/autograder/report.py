"""Build the JSON grade report and the console summary."""

import json


def build_report(suite_path, suite, graded) -> dict:
    """graded: list of (student, test_results, error_or_None), in grading order."""
    max_score = sum(case.max_points for case in suite)
    results = []
    for student, tests, error in graded:
        results.append({
            "student": student,
            "score": sum(t["distance_points"] + t["path_points"] for t in tests),
            "max_score": max_score,
            "error": error,
            "tests": tests,
        })
    return {"suite": str(suite_path), "max_score": max_score, "results": results}


def write_report(report: dict, path) -> None:
    with open(path, "w") as f:
        json.dump(report, f, indent=2)
        f.write("\n")


def print_summary(report: dict) -> None:
    print(f"suite: {report['suite']}  (max score {report['max_score']})")
    for result in report["results"]:
        print(f"\n{result['student']}: {result['score']}/{result['max_score']}")
        if result["error"]:
            print(f"  ! {result['error']}")
            continue
        for t in result["tests"]:
            got = t["distance_points"] + t["path_points"]
            print(f"  {t['name']:<22} {got:>3}/{t['max_points']:<3} {t['status']}")
