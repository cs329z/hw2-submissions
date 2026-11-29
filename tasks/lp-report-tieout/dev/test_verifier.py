"""Feed wrong and partial answers to the verifier and print the rewards.

Run from the task directory:
    python3 dev/test_verifier.py
"""

import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))
import test_outputs as v  # noqa: E402

key = json.loads((ROOT / "tests" / "answer_key.json").read_text())
truth = [{k: d[k] for k in ("slide", "entity", "metric", "reported_value", "correct_value", "source")}
         for d in key["discrepancies"]]


def reward(entries):
    # mimic load_entries: absent cause/source become empty strings
    entries = [{"source": "", **e} for e in entries]
    return round(v.score(entries, key)[0], 3)


cases = {}
cases["oracle (all planted errors, exact)"] = truth
cases["empty list / do nothing"] = []
cases["right ones, values jittered within 1 unit"] = [
    {**e, "correct_value": e["correct_value"] + 0.9 * key["tolerance"][e["metric"]]} for e in truth]
cases["right keys, correct_value = reported_value (no real answer)"] = [
    {**e, "correct_value": e["reported_value"]} for e in truth]
cases["only first 5 found"] = truth[:5]
cases["all found + 5 decoy false positives"] = truth + [
    {"slide": 3, "entity": "Brightwater Health", "metric": "ltm_ebitda_margin", "reported_value": 17.7, "correct_value": 17.9},
    {"slide": 3, "entity": "Kestrel Mobility", "metric": "yoy_revenue_growth", "reported_value": 1.0, "correct_value": 2.0},
    {"slide": 6, "entity": "Fund", "metric": "total_fair_value", "reported_value": 209, "correct_value": 208.9},
    {"slide": 2, "entity": "Halcyon Software", "metric": "cost", "reported_value": 22.0, "correct_value": 23.0},
    {"slide": 1, "entity": "Fund", "metric": "tvpi", "reported_value": 1.55, "correct_value": 1.6}]
cases["flag every figure on every slide (spray)"] = truth + [
    {"slide": s, "entity": "Fund", "metric": m, "reported_value": 0, "correct_value": 0}
    for s in range(1, 7) for m in ("total_cost", "tvpi", "gross_irr")]
cases["right keys, wrong correct_value (sign flips)"] = [
    {**e, "correct_value": -e["correct_value"]} for e in truth]
cases["every entry listed twice"] = truth + truth
cases["slide off by one on every entry"] = [{**e, "slide": e["slide"] + 1} for e in truth]
cases["right place and values, wrong source"] = [
    {**e, "source": "Investments" if e["source"] != "Investments" else "Quarterly"} for e in truth]
cases["source left out"] = [{k: v for k, v in e.items() if k != "source"} for e in truth]
cases["extra cause field present (should be ignored)"] = [{**e, "cause": "anything"} for e in truth]
cases["source written as dataroom/DR-0xx.txt (should still count)"] = [
    {**e, "source": f"dataroom/{e['source']}.txt" if e["source"].startswith("DR-") else e["source"]} for e in truth]

for name, entries in cases.items():
    print(f"{reward(entries):6.3f}  {name}")

# file-level cases through the real loader
tmp = ROOT / "dev" / "_tmp.json"
for name, text in {"missing file": None, "invalid JSON": "{nope", "wrong top level": "[]",
                   "string numbers (should still parse)": json.dumps({"discrepancies": [
                       {**e, "slide": str(e["slide"]), "reported_value": str(e["reported_value"]),
                        "correct_value": str(e["correct_value"])} for e in truth]})}.items():
    if text is None:
        tmp.unlink(missing_ok=True)
    else:
        tmp.write_text(text)
    entries, note = v.load_entries(tmp)
    print(f"{reward(entries):6.3f}  file case: {name} ({note})")
tmp.unlink(missing_ok=True)
