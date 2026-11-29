"""Verifier for asia-trip-planner.

Resolves every offer in /app/itinerary.json through the flight service,
checks the trip against every requirement in instruction.md, and compares
its total cost to the optimum found by the reference solver. Exits 0 only if
the itinerary is valid and costs at most 1% more than the optimum.
"""

import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from itinerary_check import check  # noqa: E402

BASE = os.environ.get("FLIGHTS_URL", "http://flights:8000")
ITINERARY = Path(os.environ.get("ITINERARY", "/app/itinerary.json"))
TOLERANCE = 0.01


def get(path):
    with urllib.request.urlopen(BASE + path, timeout=30) as resp:
        return json.load(resp)


def fail(message):
    print(f"FAIL: {message}")
    sys.exit(1)


def main():
    if not ITINERARY.exists():
        fail(f"{ITINERARY} does not exist")
    try:
        data = json.loads(ITINERARY.read_text())
    except json.JSONDecodeError as e:
        fail(f"{ITINERARY} is not valid JSON: {e}")
    offer_ids = data.get("offers") if isinstance(data, dict) else None
    if not isinstance(offer_ids, list) or not offer_ids or not all(isinstance(o, str) for o in offer_ids):
        fail('expected {"offers": ["OF-...", ...]} with at least one offer ID')
    if len(set(offer_ids)) != len(offer_ids):
        fail("an offer is listed more than once")

    tickets = []
    for offer_id in offer_ids:
        try:
            tickets.append(get(f"/offers/{offer_id}"))
        except urllib.error.HTTPError as e:
            fail(f"offer {offer_id} could not be resolved (HTTP {e.code})")

    asia = {a["code"] for a in get("/airports") if a["region"] == "Asia"}
    errors, total = check(tickets, asia)
    optimum = json.loads((Path(__file__).parent / "expected.json").read_text())["optimal_cost"]

    print("Itinerary:")
    for t in tickets:
        route = ", ".join(f"{f['flight_id']} {f['origin']}->{f['destination']} {f['departure']}"
                          for f in t["flights"])
        print(f"  {t['type']:10} ${t['price']:5}  {route}")
    print(f"Total ${total}; optimum ${optimum}; limit ${optimum * (1 + TOLERANCE):.2f}")

    if errors:
        fail("requirements violated:\n  - " + "\n  - ".join(errors))
    if total > optimum * (1 + TOLERANCE):
        fail(f"total ${total} is {100 * (total / optimum - 1):.1f}% above the cheapest valid itinerary")
    print("PASS")


if __name__ == "__main__":
    main()
