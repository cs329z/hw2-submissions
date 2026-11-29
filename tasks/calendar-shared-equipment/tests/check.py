import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

program = Path("/app/availability.py")
if not program.is_file() or program.is_symlink():
    sys.exit("Missing /app/availability.py")

cases = json.loads(Path(__file__).with_name("cases.json").read_text())
passed, total = Counter(), Counter()
for case in cases:
    group = case["group"]
    total[group] += 1
    try:
        process = subprocess.run(
            [sys.executable, str(program)], input=json.dumps(case["request"]),
            capture_output=True, text=True, timeout=15, check=True,
            user=65534, group=65534, extra_groups=[],
            env={"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8"},
        )
        actual = json.loads(process.stdout)
    except (subprocess.SubprocessError, ValueError) as exc:
        print(f"{group}: {type(exc).__name__}")
        continue
    if json.dumps(actual, sort_keys=True) == json.dumps(case["expected"], sort_keys=True):
        passed[group] += 1

for group, count in total.items():
    print(f"{group}: {passed[group]}/{count}")
print(f"Total: {sum(passed.values())}/{len(cases)}")
sys.exit(sum(passed.values()) != len(cases))
