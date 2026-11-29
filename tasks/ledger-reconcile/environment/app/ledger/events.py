"""Read Payflow event exports and pick out the events that move revenue."""

import json

REVENUE_TYPES = {
    "charge.succeeded",
    "charge.refunded",
    "charge.dispute.funds_withdrawn",
}


def load_events(path):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def revenue_events(events):
    """The events that affect the report, each once, in export order."""
    seen = set()
    selected = []
    for event in events:
        # Payflow retries webhook deliveries, so an event can appear twice.
        key = (event["type"], event["data"]["object"]["id"])
        if key in seen:
            continue
        seen.add(key)
        if event["type"] in REVENUE_TYPES:
            selected.append(event)
    return selected
