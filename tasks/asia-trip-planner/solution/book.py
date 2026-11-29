"""Books the reference itinerary (answer.json) through the flight service.

The optimal tickets were found offline by solver.py, which reads the full
fare data. This script looks each ticket up through the public search API to
get its offer_id, then writes /app/itinerary.json.
"""

import json
import os
import urllib.parse
import urllib.request
from pathlib import Path

BASE = os.environ.get("FLIGHTS_URL", "http://flights:8000")


def get(path, **params):
    url = f"{BASE}{path}?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(url) as resp:
        return json.load(resp)


def find(path, flight_ids, **params):
    page = 1
    while True:
        data = get(path, page=page, **params)
        for offer in data["results"]:
            if [f["flight_id"] for f in offer["flights"]] == flight_ids:
                return offer
        if data["next_page"] is None:
            raise LookupError(f"no offer for {flight_ids} in {path} {params}")
        page += 1


answer = json.loads((Path(__file__).parent / "answer.json").read_text())
offers = []
for ticket in answer["tickets"]:
    flights = ticket["flights"]
    ids = [f["flight_id"] for f in flights]
    first_date = ids[0][-8:]
    first_date = f"{first_date[:4]}-{first_date[4:6]}-{first_date[6:]}"
    if ticket["kind"] == "one-way":
        offer = find("/search/one-way", ids, **{"from": flights[0]["origin"]},
                     date=first_date, to=flights[-1]["destination"])
    elif ticket["kind"] == "round-trip":
        offer = find("/search/round-trip", ids, **{"from": "SFO"}, to=flights[0]["destination"],
                     return_from=flights[1]["origin"], depart_date=first_date)
    else:
        offer = find("/search/multi-city", ids, **{"from": flights[0]["origin"]},
                     date=first_date, via=flights[0]["destination"], to=flights[1]["destination"])
    print(f"{offer['type']:10} ${offer['price']:5}  {' + '.join(ids)}  -> {offer['offer_id']}")
    offers.append(offer)

total = sum(o["price"] for o in offers)
assert total == answer["cost"], (total, answer["cost"])
out = Path(os.environ.get("ITINERARY", "/app/itinerary.json"))
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps({"offers": [o["offer_id"] for o in offers]}, indent=2))
print(f"total ${total}")
