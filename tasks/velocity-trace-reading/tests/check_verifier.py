"""Checks of the verifier itself. Not used when the task is scored; run it by hand:

    python tasks/velocity-trace-reading/tests/check_verifier.py

It builds answer files that should be accepted (correct answers in different forms) and ones that should be
rejected (incomplete answers and plausible shortcuts), runs score.py on each, and compares the reward with what is expected.
"""
import copy, json, math, os, random, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TRUTH = json.load(open(os.path.join(HERE, "truth.json")))

def reward(build):
    """Run score.py on the files written by build(output_dir) and return the reward it gives."""
    d = tempfile.mkdtemp(); out = os.path.join(d, "app", "output"); logs = os.path.join(d, "logs"); os.makedirs(out)
    build(out)
    env = dict(os.environ, APP_DIR=os.path.join(d, "app"), TESTS_DIR=HERE, LOGS_DIR=logs)
    subprocess.run([sys.executable, os.path.join(HERE, "score.py")], env=env, capture_output=True)
    return open(os.path.join(logs, "reward.txt")).read().strip()

def answers(change=lambda chart, name, x, y, curve: y, charts=None, skip=lambda chart, name: False):
    """The true answers as {chart: [(name, x, y), ...]}, with each y passed through change()."""
    return {c: [(n, float(x), change(c, n, float(x), y, cv)) for n, cv in ch["curves"].items() if not skip(c, n)
                for x, y in cv["points"].items()]
            for c, ch in TRUTH.items() if charts is None or c in charts}

def files(rows, header="series,x,y", line=lambda n, x, y: f"{n},{x},{y}", extra=()):
    def build(out):
        for c, r in rows.items():
            with open(os.path.join(out, f"{c}.csv"), "w") as f:
                f.write("\n".join([header] + [line(*t) for t in r] + list(extra)) + "\n")
    return build

random.seed(1)
true = answers()
middle = {(c, n): sorted(cv["points"].values())[len(cv["points"]) // 2] for c, ch in TRUTH.items() for n, cv in ch["curves"].items()}

panels_swapped = dict(true)   # panel b answered with panel a's values
a_rows = [t for t in true["chart_02"] if t[0].startswith("a-")]
b_x = {}
for n, x, y in true["chart_02"]:
    if n.startswith("b-"): b_x.setdefault(n, []).append(x)
panels_swapped["chart_02"] = a_rows + [(n, x, y) for n, xs in b_x.items()
                                       for x, (_, _, y) in zip(xs, [t for t in a_rows if t[0] == n.replace("b-", "a-")])]

styles_swapped = dict(true)   # dashed and dash-dot curves exchanged
other = {"a-dashed": "a-dash-dot", "a-dash-dot": "a-dashed", "b-dashed": "b-dash-dot", "b-dash-dot": "b-dashed"}
by = {}
for n, x, y in true["chart_02"]: by.setdefault(n, []).append(y)
styles_swapped["chart_02"] = [(n, x, (by[other[n]][i % len(by[other[n]])] if n in other else y))
                              for n in by for i, (x, y) in enumerate([(x, y) for m, x, y in true["chart_02"] if m == n])]

def one_changed(chart, index, new_y):
    rows = copy.deepcopy(true); n, x, y = rows[chart][index]; rows[chart][index] = (n, x, new_y(y)); return rows

ACCEPT = {
    "the true values": files(true),
    "values rounded to 3 significant figures": files(answers(lambda c, n, x, y, cv: float(f"{y:.3g}"))),
    "random error up to 1% of the y range on every value": files(answers(lambda c, n, x, y, cv: y + random.uniform(-0.01, 0.01) * cv["y_range"])),
    "every value shifted by 1.5% of the y range": files(answers(lambda c, n, x, y, cv: y + 0.015 * cv["y_range"])),
    "rows shuffled, capitalised header, spaces around values": files({c: random.sample(r, len(r)) for c, r in true.items()},
                                                                    header="Series, X, Y", line=lambda n, x, y: f" {n} , {x} , {y}"),
    "an extra row for a series that does not exist": files(true, extra=["bogus,1.0,5"]),
}
REJECT = {
    "empty output folder": lambda out: None,
    "files with a header and no rows": files({c: [] for c in TRUTH}),
    "three of the four charts": files(answers(charts=["chart_01", "chart_02", "chart_03"])),
    "one curve left out (red in chart_01, two values)": files(answers(skip=lambda c, n: (c, n) == ("chart_01", "red"))),
    "one value missing": files({c: (r[1:] if c == "chart_04" else r) for c, r in true.items()}),
    "every row given twice": files({c: r + r for c, r in true.items()}),
    "every y set to 0": files(answers(lambda c, n, x, y, cv: 0.0)),
    "each curve reported as a flat line at its middle value": files(answers(lambda c, n, x, y, cv: middle[(c, n)])),
    "y given in pixel rows instead of axis units": files(answers(lambda c, n, x, y, cv: 600 - y / cv["y_range"] * 500)),
    "every value shifted by 2.5% of the y range": files(answers(lambda c, n, x, y, cv: y + 0.025 * cv["y_range"])),
    "chart_03 read as if its y-axis started at 0 (every value 100 too high)": files(answers(lambda c, n, x, y, cv: y + 100 if c == "chart_03" else y)),
    "hidden red curve in chart_04 reported 5% of the range off": files(answers(lambda c, n, x, y, cv: y + 0.05 * cv["y_range"] if (c, n) == ("chart_04", "red") else y)),
    "dashed and dash-dot curves exchanged in chart_02": files(styles_swapped),
    "panel a's values given for panel b in chart_02": files(panels_swapped),
    "a single value off by 3% of the y range": files(one_changed("chart_04", 40, lambda y: y + 30)),
    "a single value given as NaN": files(one_changed("chart_03", 5, lambda y: math.nan)),
}

bad = 0
for want, group in (("1", ACCEPT), ("0", REJECT)):
    print("Should be accepted (reward 1):" if want == "1" else "\nShould be rejected (reward 0):")
    for label, build in group.items():
        got = reward(build); bad += got != want
        print(f"  {'ok   ' if got == want else 'WRONG'} reward {got}  {label}")
print(f"\n{len(ACCEPT) + len(REJECT) - bad} of {len(ACCEPT) + len(REJECT)} checks behaved as expected")
sys.exit(1 if bad else 0)
