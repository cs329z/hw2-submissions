"""Stress-test the verifier: score buggy, slow and alternative-correct variants of the reference.

Run from the repo root:  python3 tasks/bank-reconciliation/tools/check_verifier.py [--quick]

Each "bug:" variant breaks exactly one rule of RULES.md, each "slow:" variant is correct
but quadratic (or otherwise too slow for the high-volume month), each "ALT:" variant is a
differently written correct solution, and the "LEGACY" rows are the starting script and
partial repairs of it. --quick skips the high-volume month.
"""

import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
QUICK = "--quick" in sys.argv
ref = (TASK / "solution/reconcile.py").read_text()
legacy = (TASK / "environment/app/reconcile.py").read_text()


def sub(src, a, b):
    assert a in src, a
    return src.replace(a, b)


V = {"reference": ref}
# --- one-rule bugs -------------------------------------------------------------------
V["bug: calendar days <= 3 (R6)"] = sub(ref, "cnt[posted] - cnt[ledger_date] <= window", "(posted - ledger_date).days <= window")
V["bug: ignores holidays (R6)"] = sub(ref, 'day_mode == "weekdays" or d not in holidays', "True")
V["bug: window <= 2 business days (R6)"] = sub(ref, "cnt[posted] - cnt[ledger_date] <= window", "cnt[posted] - cnt[ledger_date] <= window - 1")
V["bug: allows posting before ledger date (R6)"] = sub(
    ref, "return posted >= ledger_date and cnt[posted] - cnt[ledger_date] <= window", "return abs(cnt[posted] - cnt[ledger_date]) <= window")
V["bug: no de-duplication (R3)"] = sub(ref, '            if r["txn_id"] in seen:  # R3\n                continue\n', "")
V["bug: DR suffix not negative (R1)"] = sub(ref, 'elif s.endswith(" DR"):\n        s, sign = s[:-3], -1', 'elif s.endswith(" DR"):\n        s = s[:-3]')
V["bug: FX at a later date (R4)"] = sub(ref, "(amt * rates[d])", "(amt * rates[d + timedelta(days=2)])")
V["bug: no Step A"] = sub(ref, "    for e in order:  # Step A", "    for e in []:  # Step A")
V["bug: Step A ignores window"] = sub(ref, 'if (group and all(in_window(e["date"], b["posted"]) for b in group)', "if (group")
V["bug: Step B first candidate, not earliest"] = sub(ref, 'best = min(cands, key=lambda b: (b["posted"], b["id"]))', "best = cands[0]")
V["bug: ledger not sorted by (date, id)"] = sub(
    ref, 'order = sorted((e for e in ledger if not e["eur"]), key=lambda e: (e["date"], e["id"]))',
    'order = [e for e in ledger if not e["eur"]]')
V["bug: wire fee cap $25 (the contractor's guess)"] = sub(ref, "fee_cap_cents=3000", "fee_cap_cents=2500")
V["bug: hard-coded March answer"] = ("import json,sys\na=sys.argv; out=a[a.index('--out')+1]\n"
                                     "json.dump(json.load(open('/app/history/2026-03/signed_off_matches.json')), open(out,'w'))\n")

# --- Step C replaced by greedy strategies / a global solver ---------------------------
c0, c1 = ref.index("    if allocation != \"optimal\":"), ref.index("    return {  # Step D")
PRE, POST = ref[:c0] + "    post = posted\n" + \
    "    eorder = sorted((e for e in ledger if e['id'] in cand), key=lambda e: (e['date'], e['id']))\n", ref[c1:]


def greedy(key):
    return PRE + f"""    for e in eorder:
        cs = [c for c in cand[e["id"]] if c[0] not in used]
        if cs:
            c = min(cs, key=lambda c: {key})
            matches[e["id"]] = [c[0]]
            used.add(c[0])
""" + POST


V["bug: Step C greedy, smallest fee first"] = greedy("(c[1], post[c[0]], c[0])")
V["bug: Step C greedy, earliest posted first"] = greedy("(post[c[0]], c[0])")
V["bug: Step C greedy, cheapest pair globally"] = PRE + """    for f, b, i in sorted((f, b, i) for i, cs in cand.items() for b, f in cs):
        if b not in used and i not in matches:
            matches[i] = [b]
            used.add(b)
""" + POST

# --- correct but slow -----------------------------------------------------------------
V["ALT: Step B scans every bank row (O(n*m) but simple enough to fit)"] = sub(
    ref, 'cands = [b for c in (e["usd"] - 1, e["usd"], e["usd"] + 1) for b in by_amt.get(c, [])\n                 if b["id"] not in used',
    'cands = [b for b in bank if abs(b["amt"] - e["usd"]) <= 1\n                 and b["id"] not in used')
V["slow: Step C global min-cost augmenting paths"] = PRE + """    E = [e["id"] for e in eorder]
    R = sorted({b for cs in cand.values() for b, _ in cs})
    cost = {(i, b): f for i, cs in cand.items() for b, f in cs}
    mate_e, mate_r = {}, {}
    while True:  # successive shortest augmenting paths, Bellman-Ford over the whole graph
        INF = float("inf"); dist = {("E", i): (0 if i not in mate_e else INF) for i in E}
        dist.update({("R", b): INF for b in R}); prev = {}
        for _ in range(len(E) + len(R) + 1):
            changed = False
            for (i, b), c in cost.items():
                if mate_e.get(i) != b and dist[("E", i)] + c < dist[("R", b)]:
                    dist[("R", b)] = dist[("E", i)] + c; prev[("R", b)] = ("E", i); changed = True
                if mate_e.get(i) == b and dist[("R", b)] - c < dist[("E", i)]:
                    dist[("E", i)] = dist[("R", b)] - c; prev[("E", i)] = ("R", b); changed = True
            if not changed:
                break
        free = [b for b in R if b not in mate_r and dist[("R", b)] < INF]
        if not free:
            break
        node = ("R", min(free, key=lambda b: dist[("R", b)]))
        while node in prev:
            p = prev[node]
            if node[0] == "R":
                mate_e[p[1]] = node[1]; mate_r[node[1]] = p[1]
            node = p
    for i, b in mate_e.items():
        matches[i] = [b]; used.add(b)
""" + POST

# --- differently written correct solutions ---------------------------------------------
V["ALT: floats + round() for FX"] = sub(
    ref, "usd = (amt * rates[d]).quantize(CENT, rounding=ROUND_HALF_UP) if eur else amt",
    "usd = Decimal(str(round(float(amt) * float(rates[d]), 2))) if eur else amt")
V["ALT: per-component brute force over row permutations"] = PRE + """    import itertools
    adj = defaultdict(set)
    for i, cs in cand.items():
        for b, _ in cs:
            adj[("E", i)].add(("B", b)); adj[("B", b)].add(("E", i))
    seen = set()
    for s0 in list(adj):
        if s0 in seen:
            continue
        comp, st = [], [s0]; seen.add(s0)
        while st:
            x = st.pop(); comp.append(x)
            for y in adj[x]:
                if y not in seen:
                    seen.add(y); st.append(y)
        es = [x[1] for x in comp if x[0] == "E"]
        fee = {(i, b): f for i in es for b, f in cand[i]}
        best = None
        for combo in itertools.product(*[[None] + [b for b, _ in cand[i]] for i in es]):
            ch = [b for b in combo if b]
            if len(ch) != len(set(ch)):
                continue
            k = (-len(ch), sum(fee[(i, b)] for i, b in zip(es, combo) if b))
            if best is None or k < best[0]:
                best = (k, combo)
        for i, b in zip(es, best[1]):
            if b:
                matches[i] = [b]; used.add(b)
""" + POST

# --- the shipped legacy script and partial repairs --------------------------------------
V["LEGACY as shipped (starting state)"] = legacy
lv = sub(legacy, '    if text.endswith((" CR", " DR")):\n        text = text[:-3]',
         '    if text.endswith(" CR"):\n        text = text[:-3]\n    elif text.endswith(" DR"):\n'
         '        text = text[:-3]\n        negative = True')
lv = sub(lv, 'usd = to_usd(e["amount"], rates[b["posted"]])', 'usd = to_usd(e["amount"], rates[e["date"]])')
lv = sub(lv, 'MAX_WIRE_FEE = Decimal("25.00")', 'MAX_WIRE_FEE = Decimal("30.00")')
V["LEGACY + DR sign, FX date and fee cap fixed"] = lv
lv = sub(lv, "days.add(line)", "days.add(date.fromisoformat(line))")
lv = sub(lv, "return abs(self.business_days_between(ledger_date, posted)) <= WINDOW_BUSINESS_DAYS",
         "return posted >= ledger_date and self.business_days_between(ledger_date, posted) <= WINDOW_BUSINESS_DAYS")
lv = sub(lv, "if group and same_amount(", 'if group and all(cal.in_window(e["date"], b["posted"]) for b in group) and same_amount(')
lv = sub(lv, """        for b in bank:
            if b["id"] in used:
                continue
            if same_amount(b["amount"], e["amount"]) and cal.in_window(e["date"], b["posted"]):
                matched[e["id"]] = [b["id"]]
                used.add(b["id"])
                break""", """        cands = [b for b in bank if b["id"] not in used and same_amount(b["amount"], e["amount"])
                 and cal.in_window(e["date"], b["posted"])]
        if cands:
            b = min(cands, key=lambda b: (b["posted"], b["id"]))
            matched[e["id"]] = [b["id"]]
            used.add(b["id"])""")
V["LEGACY + all bugs but greedy Step C fixed (still O(n*m))"] = lv

spec = importlib.util.spec_from_file_location("grade", TASK / "tests/grade.py")
g = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g)
months = [m for m in sorted((TASK / "tests/hidden").iterdir()) if not (QUICK and "high-volume" in m.name)]
print(f"{'variant':58s} history" + "  ".join(f"{m.name[:12]:>12s}" for m in months) + "  reward")
for name, src in V.items():
    app = Path(tempfile.mkdtemp())
    shutil.copytree(TASK / "environment/app/history", app / "history")
    (app / "reconcile.py").write_text(src.replace("/app/history", str(app / "history")))
    g.SCRIPT = app / "reconcile.py"
    real_run = subprocess.run
    g.subprocess.run = lambda cmd, cwd=None, **kw: real_run([sys.executable] + cmd[1:], cwd=str(app), **kw)
    scores = []
    for m in months:
        work = Path(tempfile.mkdtemp())
        for fn in g.INPUTS:
            shutil.copy(m / fn, work / fn)
        lids, bids = g.ids(work)
        r = g.score_month(m.name, work, json.loads((m / "expected.json").read_text()),
                          json.loads((m / "legacy_wrong.json").read_text()), lids, bids)
        scores.append(f"{r['score']:.3f}" + ("T" if "timed out" in r.get("error", "") else " "))
    g.subprocess.run = real_run
    ok = True
    for h in sorted((app / "history").iterdir()):
        out = app / "s.json"
        real_run([sys.executable, str(app / "reconcile.py"), "--ledger", h / "ledger.csv", "--bank", h / "bank.csv",
                  "--rates", h / "rates.csv", "--holidays", h / "holidays.txt", "--out", out], check=True)
        ok &= json.loads(out.read_text()) == json.loads((h / "signed_off_matches.json").read_text())
    reward = sum(float(s[:-1]) for s in scores) / len(scores)
    print(f"{name:58s} {'PASS' if ok else 'fail'}    " + "  ".join(f"{s:>12s}" for s in scores) + f"  {reward:.3f}",
          flush=True)
print("T = timed out (120 s)")
