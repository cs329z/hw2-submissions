"""Check Markdown document semantics in an isolated submission process."""
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import time

from semantic_check import compare

HERE = Path(__file__).resolve().parent
APP = Path(os.environ.get("HTML_MIGRATION_APP_DIR", "/app/submission")).resolve()
RESULTS = Path(os.environ.get("HTML_MIGRATION_RESULTS_PATH", "/logs/verifier/details.json"))
DROP_PRIVILEGES = sys.platform.startswith("linux") and os.geteuid() == 0


def copy_submission(destination):
    if not APP.is_dir() or not (APP / "main.py").is_file():
        raise ValueError("Submission must contain main.py")
    for path in [APP, *APP.rglob("*")]:
        mode = path.lstat().st_mode
        if not (stat.S_ISDIR(mode) or stat.S_ISREG(mode)):
            raise ValueError("Only regular files and directories may be submitted")
    shutil.copytree(APP, destination)
    for path in [destination, *destination.rglob("*")]:
        path.chmod(0o755 if path.is_dir() else 0o644)
        if DROP_PRIVILEGES:
            os.chown(path, 65534, 65534)


def main():
    started = time.monotonic()
    cases = json.loads((HERE / "cases.json").read_text())
    records = []
    setup_error = None
    try:
        with tempfile.TemporaryDirectory(prefix="html-migration-") as temporary:
            root = Path(temporary)
            root.chmod(0o755)
            runtime = root / "submission"
            copy_submission(runtime)
            identity = {"user": 65534, "group": 65534, "extra_groups": []} if DROP_PRIVILEGES else {}
            for case in cases:
                record = {"case": case["name"], "group": case["group"], "status": "failed"}
                records.append(record)
                remaining = 120 - (time.monotonic() - started)
                try:
                    if remaining <= 0:
                        raise TimeoutError("Verifier's 120-second execution budget exhausted")
                    result = subprocess.run(
                        [sys.executable, "-S", "main.py"], cwd=runtime,
                        input=json.dumps(case["request"]), capture_output=True, text=True,
                        timeout=min(10, remaining),
                        env={"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": str(runtime),
                             "PYTHONDONTWRITEBYTECODE": "1", "LC_ALL": "C.UTF-8"},
                        **identity)
                    if result.returncode:
                        raise ValueError("Submission exited " + str(result.returncode) + ": " + result.stderr[-3000:])
                    output = json.loads(result.stdout)
                    if not isinstance(output, dict) or not isinstance(output.get("markdown"), str):
                        raise ValueError('Expected a JSON object containing a string "markdown"')
                    request = case["request"]
                    check = compare(request["html"], output["markdown"],
                                    request.get("base_url", "https://docs.example.test/"))
                    if check["valid"]:
                        record["status"] = "passed"
                    else:
                        record["comparison"] = check
                except Exception as error:
                    record["error"] = type(error).__name__ + ": " + str(error)
                print(record["status"].upper() + " " + record["case"], flush=True)
    except Exception as error:
        setup_error = type(error).__name__ + ": " + str(error)
    passed = not setup_error and len(records) == len(cases) and all(r["status"] == "passed" for r in records)
    details = {"passed": passed, "cases_planned": len(cases), "cases_run": len(records),
               "cases_passed": sum(r["status"] == "passed" for r in records),
               "cases": records, "seconds": time.monotonic() - started}
    if setup_error:
        details["submission_error"] = setup_error
    RESULTS.parent.mkdir(parents=True, exist_ok=True)
    RESULTS.write_text(json.dumps(details, indent=2) + "\n")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
