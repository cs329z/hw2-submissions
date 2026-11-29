#!/bin/bash
set -euo pipefail

cat > /app/checkout/__main__.py <<'PY'
import argparse
import csv
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path


FIELDS = {
    "event_id",
    "occurred_at",
    "item_id",
    "action",
    "person",
    "supersedes_event_id",
}


def load_catalog(path):
    with path.open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not rows or any(not row.get("item_id") or not row.get("name") for row in rows):
        raise ValueError("Catalog rows require item_id and name")
    catalog = {row["item_id"].strip(): row["name"].strip() for row in rows}
    if len(catalog) != len(rows):
        raise ValueError("Catalog item IDs must be unique")
    return catalog


def normalize_time(value):
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"Invalid occurred_at value: {value!r}") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("occurred_at must include a timezone")
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_upload(upload, catalog):
    events = {}
    with upload.open(newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames is None or not FIELDS.issubset(reader.fieldnames):
            raise ValueError("Upload is missing required event columns")
        for line, row in enumerate(reader, start=2):
            event_id = (row.get("event_id") or "").strip()
            item_id = (row.get("item_id") or "").strip()
            action = (row.get("action") or "").strip().lower()
            person = (row.get("person") or "").strip()
            target = (row.get("supersedes_event_id") or "").strip() or None
            if not event_id or not item_id:
                raise ValueError(f"Line {line}: event_id and item_id are required")
            if item_id not in catalog:
                raise ValueError(f"Line {line}: unknown item_id {item_id!r}")
            if action not in {"checkout", "return"}:
                raise ValueError(f"Line {line}: action must be checkout or return")
            if action == "checkout" and not person:
                raise ValueError(f"Line {line}: checkout requires a person")
            if action == "return" and person:
                raise ValueError(f"Line {line}: return must have an empty person")
            if target == event_id:
                raise ValueError(f"Line {line}: an event cannot supersede itself")
            event = {
                "event_id": event_id,
                "occurred_at": normalize_time(row.get("occurred_at") or ""),
                "item_id": item_id,
                "action": action,
                "person": person or None,
                "supersedes_event_id": target,
            }
            if event_id in events and events[event_id] != event:
                raise ValueError(f"Line {line}: conflicting event ID {event_id!r}")
            events[event_id] = event
    return events


def read_events(ledger):
    events = {}
    if not ledger.exists():
        return events
    with ledger.open() as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            event = json.loads(line)
            event_id = event["event_id"]
            if event_id in events and events[event_id] != event:
                raise ValueError(f"Conflicting saved event ID {event_id!r}")
            events[event_id] = event
    return events


def validate_history(events):
    for event in events.values():
        target_id = event["supersedes_event_id"]
        target = events.get(target_id)
        if target is not None and target["item_id"] != event["item_id"]:
            raise ValueError(
                f"Correction {event['event_id']!r} refers to a different item"
            )
        seen = set()
        current = event
        while current is not None:
            current_id = current["event_id"]
            if current_id in seen:
                raise ValueError("Correction history contains a cycle")
            seen.add(current_id)
            current = events.get(current["supersedes_event_id"])


def write_events(ledger, events):
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=ledger.parent, delete=False
    ) as stream:
        for event_id in sorted(events):
            stream.write(json.dumps(events[event_id], sort_keys=True) + "\n")
        temp_path = Path(stream.name)
    os.replace(temp_path, ledger)


def import_events(upload, data_dir, catalog_path=Path("/app/catalog.csv")):
    catalog = load_catalog(Path(catalog_path))
    incoming = parse_upload(Path(upload), catalog)
    ledger = Path(data_dir) / "events.jsonl"
    events = read_events(ledger)
    merged = dict(events)
    for event_id, event in incoming.items():
        previous = merged.get(event_id)
        if previous is not None and previous != event:
            raise ValueError(f"Conflicting event ID {event_id!r}")
        merged[event_id] = event
    validate_history(merged)
    added = len(merged) - len(events)
    if added:
        write_events(ledger, merged)
    return added


def inventory(catalog, data_dir):
    ledger = Path(data_dir) / "events.jsonl"
    events = read_events(ledger)
    validate_history(events)
    superseded = {
        event["supersedes_event_id"]
        for event in events.values()
        if event["supersedes_event_id"] in events
    }
    active = sorted(
        (event for event_id, event in events.items() if event_id not in superseded),
        key=lambda event: (event["occurred_at"], event["event_id"]),
    )
    states = {
        item_id: {
            "item_id": item_id,
            "name": name,
            "status": "available",
            "checked_out_to": None,
        }
        for item_id, name in catalog.items()
    }
    for event in active:
        state = states[event["item_id"]]
        if event["action"] == "checkout":
            state["status"] = "checked_out"
            state["checked_out_to"] = event["person"]
        else:
            state["status"] = "available"
            state["checked_out_to"] = None
    return [states[item_id] for item_id in sorted(states)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--catalog", type=Path, default=Path("/app/catalog.csv"))
    parser.add_argument("--data-dir", type=Path, default=Path("/app/data"))
    commands = parser.add_subparsers(dest="command", required=True)
    import_command = commands.add_parser("import")
    import_command.add_argument("upload", type=Path)
    commands.add_parser("inventory")
    args = parser.parse_args()
    catalog = load_catalog(args.catalog)
    if args.command == "import":
        added = import_events(args.upload, args.data_dir, args.catalog)
        print(f"Imported {added} new event(s).")
    else:
        print(json.dumps(inventory(catalog, args.data_dir), indent=2))


if __name__ == "__main__":
    main()
PY
