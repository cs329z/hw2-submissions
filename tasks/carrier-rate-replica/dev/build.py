"""Build the data assets of carrier-rate-replica deterministically.

    uv run python tasks/carrier-rate-replica/dev/build.py

Writes:
  environment/app/docs/quote_history.jsonl  120 past requests + API responses (typical shipments)
  tests/cases.json                          600 hidden requests + expected responses
  solution/solve.sh                         oracle: installs the legacy logic as /app/rating/quote.py
"""

from __future__ import annotations

import json
import random
import sys
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
sys.path.insert(0, str(TASK / "environment" / "legacy"))
import rating  # noqa: E402

REMOTE = ["99501", "99701", "96813", "96720", "00901", "00725"]


def zip_code(rng: random.Random) -> str:
    if rng.random() < 0.08:
        return rng.choice(REMOTE)
    return f"{rng.randint(10, 994):03d}{rng.randint(0, 99):02d}"


def dim(rng: random.Random, lo: float, hi: float) -> float:
    return round(rng.uniform(lo, hi), 1)


def typical_package(rng: random.Random) -> dict:
    return {
        "weight_lb": round(rng.uniform(0.3, 35), 1),
        "length_in": dim(rng, 6, 30),
        "width_in": dim(rng, 4, 20),
        "height_in": dim(rng, 2, 14),
    }


def edge_package(rng: random.Random) -> dict:
    kind = rng.choice(["cube", "long", "wide", "heavy50", "heavy70", "girth", "huge", "tiny", "dimheavy"])
    if kind == "cube":  # volume around 1728 in^3
        s = round(rng.uniform(11.5, 12.6), 1)
        return {"weight_lb": round(rng.uniform(1, 8), 1), "length_in": s, "width_in": s, "height_in": round(rng.uniform(11.5, 12.6), 1)}
    if kind == "long":  # longest side around 48
        return {"weight_lb": round(rng.uniform(2, 30), 1), "length_in": round(rng.uniform(46, 50), 1), "width_in": dim(rng, 4, 12), "height_in": dim(rng, 3, 10)}
    if kind == "wide":  # second side around 30
        return {"weight_lb": round(rng.uniform(2, 30), 1), "length_in": dim(rng, 31, 40), "width_in": round(rng.uniform(29, 31), 1), "height_in": dim(rng, 3, 10)}
    if kind == "heavy50":
        return {"weight_lb": round(rng.uniform(48, 52), 1), "length_in": dim(rng, 10, 24), "width_in": dim(rng, 8, 18), "height_in": dim(rng, 6, 14)}
    if kind == "heavy70":
        return {"weight_lb": round(rng.uniform(66, 120), 1), "length_in": dim(rng, 10, 30), "width_in": dim(rng, 8, 20), "height_in": dim(rng, 6, 16)}
    if kind == "girth":  # length + girth around 130
        length = round(rng.uniform(50, 80), 1)
        side = round((130 - length) / 4 + rng.uniform(-1.5, 1.5), 1)
        return {"weight_lb": round(rng.uniform(5, 60), 1), "length_in": length, "width_in": side, "height_in": side}
    if kind == "huge":
        return {"weight_lb": round(rng.uniform(10, 150), 1), "length_in": dim(rng, 60, 108), "width_in": dim(rng, 20, 40), "height_in": dim(rng, 10, 30)}
    if kind == "tiny":
        return {"weight_lb": round(rng.uniform(0.1, 1.2), 1), "length_in": dim(rng, 1, 8), "width_in": dim(rng, 1, 6), "height_in": dim(rng, 1, 4)}
    # light but bulky: dimensional weight dominates
    return {"weight_lb": round(rng.uniform(0.5, 6), 1), "length_in": dim(rng, 18, 36), "width_in": dim(rng, 14, 28), "height_in": dim(rng, 10, 24)}


def shuffled_dims(rng: random.Random, pkg: dict) -> dict:
    """Customers enter dimensions in any order."""
    vals = [pkg["length_in"], pkg["width_in"], pkg["height_in"]]
    rng.shuffle(vals)
    return {"weight_lb": pkg["weight_lb"], "length_in": vals[0], "width_in": vals[1], "height_in": vals[2]}


def ship_date(rng: random.Random, edge: bool) -> str:
    if edge and rng.random() < 0.6:
        anchors = [date(2026, m, 1) for m in range(1, 13)] + [date(2026, 11, 22), date(2026, 11, 23), date(2026, 12, 31),
                   date(2026, 5, 31), date(2026, 2, 28), date(2026, 8, 31), date(2026, 11, 29), date(2026, 3, 1)]
        d = rng.choice(anchors) + timedelta(days=rng.choice([-1, 0, 0, 1]))
        if d.year != 2026:
            d = date(2026, 1, 1) if d.year < 2026 else date(2026, 12, 31)
        return d.isoformat()
    return (date(2026, 1, 1) + timedelta(days=rng.randint(0, 364))).isoformat()


def zip_pair(rng: random.Random, edge: bool) -> tuple[str, str]:
    origin = zip_code(rng)
    roll = rng.random()
    if edge and roll < 0.07:  # same 3-digit prefix
        return origin, origin[:3] + f"{rng.randint(0, 99):02d}"
    if edge and roll < 0.12:  # within one remote group
        group = rng.choice([["99501", "99701", "99901"], ["96813", "96720", "96801"], ["00901", "00725", "00610"]])
        return rng.choice(group), rng.choice(group)
    if edge and roll < 0.22:  # delivery-area-surcharge destinations
        return origin, f"{rng.choice(sorted(rating.DAS_PREFIXES)):03d}{rng.randint(0, 99):02d}"
    return origin, zip_code(rng)


def request(rng: random.Random, edge: bool) -> dict:
    n = rng.choices([1, 2, 3, 4, 5], weights=[50, 20, 15, 10, 5] if edge else [80, 12, 5, 2, 1])[0]
    pkgs = [shuffled_dims(rng, edge_package(rng) if (edge and rng.random() < 0.6) else typical_package(rng)) for _ in range(n)]
    origin, dest = zip_pair(rng, edge)
    return {
        "origin_zip": origin,
        "dest_zip": dest,
        "service": rng.choice(rating.SERVICES),
        "residential": rng.random() < (0.5 if edge else 0.35),
        "ship_date": ship_date(rng, edge),
        "packages": pkgs,
    }


def build_history() -> None:
    rng = random.Random(2025)
    lines = []
    for _ in range(120):
        req = request(rng, edge=False)
        req["ship_date"] = (date(2026, 1, 5) + timedelta(days=rng.randint(0, 300))).isoformat()
        assert rating.validate(req) is None
        lines.append(json.dumps({"request": req, "response": rating.quote(req)}))
    (TASK / "environment/app/docs/quote_history.jsonl").write_text("\n".join(lines) + "\n")


def build_cases() -> None:
    rng = random.Random(42)
    cases = []
    while len(cases) < 600:
        req = request(rng, edge=len(cases) % 3 != 0)  # two thirds edge-focused
        if rating.validate(req) is None:
            cases.append({"request": req, "expected": rating.quote(req)})
    (TASK / "tests/cases.json").write_text(json.dumps(cases, indent=1))


def build_solution() -> None:
    body = (TASK / "environment/legacy/rating.py").read_text()
    script = "\n".join([
        "#!/bin/bash",
        "# Oracle: install the legacy rating logic as the local replica.",
        "set -euo pipefail",
        "cat > /app/rating/quote.py <<'PYEOF'",
        body.rstrip("\n"),
        "PYEOF",
        "",
    ])
    path = TASK / "solution/solve.sh"
    path.write_text(script)
    path.chmod(0o755)


if __name__ == "__main__":
    build_history()
    build_cases()
    build_solution()
    cases = json.loads((TASK / "tests/cases.json").read_text())
    print("cases:", len(cases), "zones:", sorted({c["expected"]["zone"] for c in cases}))
