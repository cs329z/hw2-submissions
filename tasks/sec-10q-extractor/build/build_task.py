"""Assemble tasks/<id>/ data files from the scratchpad filings and answer keys.

Usage: build_task.py SCRATCH TASK_DIR
Writes environment/filings/*.htm, environment/answers.json (dev key),
tests/hidden/*.htm and tests/answers.json (hidden key with tolerances),
and makes two "canary" hidden filings whose quarterly revenue is edited."""
import json, os, random, re, shutil, sys

scratch, task = sys.argv[1:3]
truth = json.load(open(f"{scratch}/edgar2/truth_all.json"))
split = json.load(open(f"{scratch}/edgar2/split.json"))
src = f"{scratch}/edgar2/stripped"
env_dir, hid_dir = f"{task}/environment/filings", f"{task}/tests/hidden"
for d in (env_dir, hid_dir):
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)

def tol(t, f):
    return t["tolerance"].get(f, 0.0)

dev_key, mapping = {}, {}
for i, fn in enumerate(split["dev"], 1):
    name = f"filing_{i:02d}.htm"
    shutil.copy(f"{src}/{fn}", f"{env_dir}/{name}")
    dev_key[name] = truth[fn]["values"]
    mapping[name] = fn
json.dump(dev_key, open(f"{task}/environment/answers.json", "w"), indent=2)

rng = random.Random(7)
hidden = list(split["hidden"])
rng.shuffle(hidden)
canaries = [fn for fn in hidden if fn != "1045810.htm"][:2]
hid_key = {}
for i, fn in enumerate(hidden, 1):
    name = f"hidden_{i:02d}.htm"
    vals = dict(truth[fn]["values"])
    html = open(f"{src}/{fn}", encoding="ascii", errors="replace").read()
    canary = None
    if fn in canaries:
        # Edit current-quarter revenue everywhere it is printed with the same digits.
        rev = vals["revenue"]
        unit = 1e6 if tol(truth[fn], "revenue") >= 5e5 else 1e3 if tol(truth[fn], "revenue") >= 500 else 1.0
        if unit == 1e6 and abs(rev / 1e6 - round(rev / 1e6)) > 1e-9:
            unit = 1e5  # printed with one decimal in millions
        printed = rev / unit
        if unit == 1e5:
            old = f"{rev / 1e6:,.1f}"
            new_v = round(rev / 1e6 * 1.0731, 1)
            new = f"{new_v:,.1f}"
            vals["revenue"] = new_v * 1e6
        else:
            old = f"{round(printed):,}"
            new_v = round(printed * 1.0731)
            new = f"{new_v:,}"
            vals["revenue"] = new_v * unit
        n = len(re.findall(r"(?<![\d,.])" + re.escape(old) + r"(?![\d,]|\.\d)", html))
        html = re.sub(r"(?<![\d,.])" + re.escape(old) + r"(?![\d,]|\.\d)", new, html)
        canary = {"old": old, "new": new, "replaced": n}
    open(f"{hid_dir}/{name}", "w", encoding="ascii").write(html)
    hid_key[name] = {"values": vals, "tolerance": truth[fn]["tolerance"]}
    mapping[name] = fn + (f" (canary {canary})" if canary else "")
json.dump(hid_key, open(f"{task}/tests/answers.json", "w"), indent=2)
json.dump(mapping, open(f"{scratch}/edgar2/name_map.json", "w"), indent=1)
print("dev", len(dev_key), "hidden", len(hid_key))
for k, v in mapping.items():
    if "canary" in v:
        print(k, v)
