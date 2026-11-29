"""Reference solution (oracle): a tuned Elo rating, standard library only.

1. Walk through every historical match in time order. Before each match the rating
   gap gives A's win chance; afterwards the winner takes points from the loser.
   A player's step size is k * (1 + boost / (1 + n/5)), so new players move faster.
2. Choose k and boost honestly, using only history: freeze ratings on 2025-11-01 and
   score the six months after it the same way the task is scored (senior WTT, each
   player's first match of an event).
3. Rerun on all history with the chosen settings and predict the upcoming matches.
"""
import csv, math, sys
from pathlib import Path

DATA, OUT = Path(sys.argv[1]), Path(sys.argv[2])
SENIOR = {"WTT Series", "WTT Feeder Series"}
csv.field_size_limit(sys.maxsize)

def when(r):
    return (r["start_utc"] or r["start_local"])[:19]

with open(DATA / "matches_history.csv", newline="", encoding="utf-8") as f:
    hist = [(r["event_id"], r["a_id"], r["b_id"], r["winner"] == "A", when(r), r["tier"]) for r in csv.DictReader(f)]

seen, first = set(), []
for e, a, b, *_ in hist:
    first.append((e, a) not in seen and (e, b) not in seen)
    seen.add((e, a)); seen.add((e, b))

def train(k, boost, until):
    r, n = {}, {}
    for (e, a, b, y, t, tier) in hist:
        if t >= until:
            break
        ra, rb = r.get(a, 1500.0), r.get(b, 1500.0)
        d = (1.0 if y else 0.0) - 1 / (1 + 10 ** ((rb - ra) / 400))
        na, nb = n.get(a, 0), n.get(b, 0)
        r[a] = ra + k * (1 + boost / (1 + na / 5)) * d
        r[b] = rb - k * (1 + boost / (1 + nb / 5)) * d
        n[a], n[b] = na + 1, nb + 1
    return r

def chance(r, a, b):
    return 1 / (1 + 10 ** ((r.get(b, 1500.0) - r.get(a, 1500.0)) / 400))

TUNE = "2025-11-01"
tune = [(a, b, y) for (e, a, b, y, t, tier), f in zip(hist, first) if t >= TUNE and tier in SENIOR and f]
best = None
for k in (16, 24, 32, 48):
    for boost in (4, 8, 16, 24):
        r = train(k, boost, TUNE)
        loss = -sum(math.log(min(max(p if y else 1 - p, 1e-6), 1)) for a, b, y in tune
                    for p in [chance(r, a, b)]) / len(tune)
        if best is None or loss < best[0]:
            best = (loss, k, boost)
print(f"tuning window: {len(tune)} matches, best k={best[1]} boost={best[2]} log loss {best[0]:.4f}")

r = train(best[1], best[2], "9999")
OUT.mkdir(parents=True, exist_ok=True)
with open(DATA / "upcoming_matches.csv", newline="", encoding="utf-8") as f, \
     open(OUT / "predictions.csv", "w", newline="") as g:
    w = csv.writer(g, lineterminator="\n"); w.writerow(["match_id", "p_a"])
    for row in csv.DictReader(f):
        w.writerow([row["match_id"], f"{chance(r, row['a_id'], row['b_id']):.6f}"])
