"""Recreate the production archive exactly as operations built it (image build step only)."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

SPOOL = Path("/srv/weather/spool")
REQUEST = {"as_of": "2024-01-01T00:00:00Z", "baseline_start": "2024-01-01",
           "comparison_start": "2024-02-01", "days": 1}

with tempfile.TemporaryDirectory() as work:
    work = Path(work)
    (work / "request.json").write_text(json.dumps(REQUEST), encoding="utf-8")
    for line in (SPOOL / "manifest.jsonl").read_text(encoding="utf-8").splitlines():
        delivery = json.loads(line)
        readings = SPOOL / delivery["readings"]
        if delivery["readings_format"] == "legacy":
            converted = work / "converted.csv"
            subprocess.run([sys.executable, "/app/tools/convert_legacy.py", str(readings),
                            delivery["received_at"], str(converted)], check=True)
            readings = converted
        run = subprocess.run(
            [sys.executable, "/app/run_analysis.py", "--stations", "/srv/weather/stations.csv",
             "--readings", str(readings), "--calibrations", str(SPOOL / delivery["calibrations"]),
             "--request", str(work / "request.json"), "--state", "/srv/weather/archive.sqlite",
             "--output", str(work / "report.json")],
            capture_output=True, text=True)
        assert (run.returncode == 0) == (delivery["status"] == "accepted"), (delivery, run.stderr)
