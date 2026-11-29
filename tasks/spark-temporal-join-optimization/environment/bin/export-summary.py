"""Summarize the public run and compare its CSV rows with the original run."""
import csv
import hashlib
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

run = Path(sys.argv[1])
stages = defaultdict(list)
plan = None
for path in (run / "events").glob("app-*"):
    with path.open() as events:
        for line in events:
            event = json.loads(line)
            if event["Event"].endswith(("SparkListenerSQLExecutionStart", "SparkListenerSQLAdaptiveExecutionUpdate")):
                plan = event
            if event["Event"] == "SparkListenerTaskEnd" and event["Task End Reason"]["Reason"] == "Success":
                stages[event["Stage ID"]].append(event["Task Metrics"]["Executor Run Time"])

if plan:
    plan_file = run / "plan.txt"
    plan_file.write_text(plan["physicalPlanDescription"])
    print(f"Last SQL execution plan (full details in {plan_file}):")
    def show_nodes(node, depth=0):
        print("  " * depth + node["nodeName"])
        for child in node["children"]:
            show_nodes(child, depth + 1)
    show_nodes(plan["sparkPlanInfo"])

for stage, times in sorted(stages.items()):
    print(f"Stage {stage}: {len(times)} tasks, median {statistics.median(times):g} ms, max {max(times)} ms")

files = list(Path("/app/data/output/ship_from_mismatches").glob("part-*.csv"))
if len(files) != 1:
    sys.exit(f"Expected one CSV part, found {len(files)}")
header = "order_id,seller_id,seller_name,ship_from_address,registered_address,amount".split(",")
with files[0].open(newline="") as stream:
    rows = list(csv.reader(stream))
has_header = rows[:1] == [header]
if has_header:
    rows.pop(0)
digest = hashlib.sha256()
for row in sorted(rows):
    digest.update((json.dumps(row) + "\n").encode())
print(f"Rows: {len(rows)}, header: {has_header}")
baseline = Path("/tmp/export-baseline.sha256")
if sys.argv[2] == "baseline":
    baseline.write_text(digest.hexdigest())
    print("Baseline saved")
elif baseline.exists():
    print("Rows match baseline:", digest.hexdigest() == baseline.read_text())
else:
    print("No baseline fingerprint available")
