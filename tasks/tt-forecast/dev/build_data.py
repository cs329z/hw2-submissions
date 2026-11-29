"""Build the tt-forecast task data from Charlie's table-tennis project (read-only).

Source: ~/table-tennis-model/data/{matches_all,players,events,irregular_results}.csv
Writes:
  environment/data/matches_history.csv  every singles match before CUTOFF, oldest first
  environment/data/upcoming_matches.csv the blind matches, results removed
  environment/data/players.csv          player facts, names removed, birth year only
  environment/data/events.csv           events up to the end of the blind window
  environment/data/irregular_results.csv walkovers etc. before CUTOFF
  tests/answers.csv                     hidden: match_id, a_won

Blind matches: senior WTT (tiers "WTT Series" and "WTT Feeder Series") singles that
start in [CUTOFF, END), and only each player's FIRST match of that event. Later
rounds are left out because their very existence reveals who won the earlier ones.
Player IDs are replaced by random IDs (fixed seed) and names are dropped. Top
players can still be guessed from birth year, nationality and record.
"""
import csv, random, sys
from datetime import datetime
from pathlib import Path

SRC = Path.home() / "table-tennis-model" / "data"
TASK = Path(__file__).resolve().parents[1]
CUTOFF, END = "2026-05-01", "2026-11-01"
SENIOR = {"WTT Series", "WTT Feeder Series"}
DROP = {"a_name", "b_name", "doc_code"}
csv.field_size_limit(sys.maxsize)

def read(name):
    with open(SRC / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def when(r):
    for key in ("start_utc", "start_local"):
        v = (r.get(key) or "").strip()
        if v:
            try:
                return datetime.fromisoformat(v[:19])
            except ValueError:
                pass
    return None

matches = read("matches_all.csv")
for r in matches:
    r["_t"] = when(r)
matches = [r for r in matches if r["_t"] is not None]
matches.sort(key=lambda r: r["_t"])  # stable: ties keep source order

# random but fixed player IDs
ids = sorted({r["a_id"] for r in matches} | {r["b_id"] for r in matches}
             | {r["player_id"] for r in read("players.csv")} | {r["player_id"] for r in read("irregular_results.csv")})
rng = random.Random(20261122)
codes = rng.sample(range(100000, 1000000), len(ids))
anon = {pid: f"P{c}" for pid, c in zip(ids, codes)}

cut, end = datetime.fromisoformat(CUTOFF), datetime.fromisoformat(END)
seen, history, upcoming, answers = set(), [], [], []
for r in matches:
    first = (r["event_id"], r["a_id"]) not in seen and (r["event_id"], r["b_id"]) not in seen
    seen.add((r["event_id"], r["a_id"])); seen.add((r["event_id"], r["b_id"]))
    out = {k: v for k, v in r.items() if k not in DROP and not k.startswith("_")}
    out["a_id"], out["b_id"] = anon[r["a_id"]], anon[r["b_id"]]
    if r["_t"] < cut:
        history.append(out)
    elif r["_t"] < end and r["tier"] in SENIOR and first:
        mid = f"U{len(upcoming) + 1:05d}"
        keep = ["event_id", "event_name", "event_type", "tier", "city", "country", "continent", "gender",
                "team_rubber", "round", "start_local", "start_utc", "best_of", "a_id", "a_org", "b_id", "b_org"]
        upcoming.append({"match_id": mid, **{k: out[k] for k in keep}})
        answers.append({"match_id": mid, "a_won": 1 if r["winner"] == "A" else 0})

def write(path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields or list(rows[0]), lineterminator="\n")
        w.writeheader(); w.writerows(rows)

D = TASK / "environment" / "data"
write(D / "matches_history.csv", history)
write(D / "upcoming_matches.csv", upcoming)
write(TASK / "tests" / "answers.csv", answers)

players = []
for r in read("players.csv"):
    players.append({"player_id": anon[r["player_id"]], "gender": r["gender"], "birth_year": (r["dob"] or "")[:4],
                    "hand": r["hand"], "grip": r["grip"], "nationality": r["nationality"], "organisation": r["organisation"]})
players.sort(key=lambda r: r["player_id"])
write(D / "players.csv", players)

events = [{k: v for k, v in r.items() if k not in ("singles_matches", "point_logs")}
          for r in read("events.csv") if (r["first_match"] or "9999") < END]
write(D / "events.csv", events)

irr = [{"event_id": r["event_id"], "player_id": anon[r["player_id"]], "date": r["date"], "type": r["type"]}
       for r in read("irregular_results.csv") if (r["date"] or "9999") < CUTOFF]
write(D / "irregular_results.csv", irr)

print(f"history {len(history)}  upcoming {len(upcoming)}  players {len(players)}  events {len(events)}  irregular {len(irr)}")
print(f"A won {sum(a['a_won'] for a in answers) / len(answers):.3f} of upcoming")
