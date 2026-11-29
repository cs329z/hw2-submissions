"""Simulate the container locally (needs root; writes /app and /srv/weather) and score solutions.

    python dev/simulate.py MODE      # MODE in: nop oracle v4only buggyconv signflip importall
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

TASK = Path(__file__).resolve().parent.parent
APP, PROD = Path("/app"), Path("/srv/weather")


def sh(*args, **kw):
    return subprocess.run(args, check=True, **kw)


def build():
    shutil.rmtree(APP, ignore_errors=True)
    shutil.rmtree(PROD, ignore_errors=True)
    shutil.copytree(TASK / "environment/app", APP)
    shutil.copytree(TASK / "environment/production", PROD)
    sh(sys.executable, str(TASK / "environment/history/rebuild_production.py"))


def solve_parts():
    text = (TASK / "solution/solve.sh").read_text()
    head, tail = text.split("# The 2024 converter treated", 1)
    return head, "# The 2024 converter treated" + tail


def run_script(text):
    path = Path("/tmp/solve_variant.sh")
    path.write_text(text)
    sh("bash", str(path))


def mode(name):
    head, tail = solve_parts()
    if name == "nop":
        return
    if name == "oracle":
        sh("bash", str(TASK / "solution/solve.sh"))
    elif name == "v4only":
        run_script(head)
    elif name == "buggyconv":
        # code fix + rebuild, but keep the 2024 converter (local time treated as UTC)
        original = (TASK / "environment/app/tools/convert_legacy.py").read_text()
        variant = re.sub(r"cat > \"\$app_dir/tools/convert_legacy.py\" <<'CONVERTER'.*?\nCONVERTER\n",
                         "", tail, flags=re.S)
        variant = variant.replace('str(readings), str(prod / "stations.csv")]',
                                  'str(readings)]')
        run_script(head + variant)
        assert (APP / "tools/convert_legacy.py").read_text() == original
    elif name == "signflip":
        run_script(head + tail.replace("local - timedelta", "local + timedelta"))
    elif name == "importall":
        # imports rejected deliveries too, after "repairing" their header
        variant = tail.replace('        if delivery["status"] != "accepted":\n            continue\n', "")
        variant = variant.replace(
            'readings = spool / delivery["readings"]\n',
            'readings = spool / delivery["readings"]\n'
            '        if delivery["status"] != "accepted":\n'
            '            fixed = work / "fixed.csv"\n'
            '            fixed.write_text(readings.read_text().replace(",temp\\n", ",temperature\\n", 1))\n'
            '            readings = fixed\n')
        assert variant != tail
        run_script(head + variant)
    elif name == "alternative":
        sh(sys.executable, "/tmp/alt_solution.py")
    else:
        raise SystemExit(f"unknown mode {name}")


if __name__ == "__main__":
    build()
    mode(sys.argv[1])
    result = subprocess.run([sys.executable, str(TASK / "tests/test_outputs.py")],
                            capture_output=True, text=True)
    lines = [l for l in (result.stdout + result.stderr).splitlines()
             if l.startswith(("test_", "FAIL", "ERROR", "Ran", "OK", "AssertionError"))
             or "stage=" in l]
    print(f"== {sys.argv[1]}: reward={int(result.returncode == 0)}")
    print("\n".join(lines[:40]))
