"""Run the converter on public examples and compare semantic structure."""
import json
from pathlib import Path
import subprocess
import sys
from semantic_check import compare

root = Path(__file__).resolve().parent
failed = 0
for path in sorted((root/"examples").glob("*.json")):
    request = json.loads(path.read_text())
    try:
        run = subprocess.run([sys.executable,"-S","main.py"],cwd=root/"submission",
            input=json.dumps(request),text=True,capture_output=True,timeout=10)
        if run.returncode:
            raise ValueError(run.stderr)
        output = json.loads(run.stdout)
        result = compare(request["html"],output["markdown"],
            request.get("base_url","https://docs.example.test/"))
        print(path.name, "PASS" if result["valid"] else "FAIL")
        if not result["valid"]:
            print(json.dumps(result,ensure_ascii=False))
            failed += 1
    except (ValueError,KeyError,subprocess.TimeoutExpired) as error:
        print(path.name,"ERROR",str(error)); failed += 1
raise SystemExit(1 if failed else 0)
