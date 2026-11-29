import argparse
import csv
import json
from pathlib import Path


def load_catalog(path):
    with path.open(newline="") as stream:
        return {
            row["item_id"]: row["name"]
            for row in csv.DictReader(stream)
        }


def import_events(upload, data_dir):
    data_dir.mkdir(parents=True, exist_ok=True)
    ledger = data_dir / "events.jsonl"
    with upload.open(newline="") as stream, ledger.open("a") as output:
        for row in csv.DictReader(stream):
            output.write(json.dumps(row) + "\n")


def inventory(catalog, data_dir):
    states = {
        item_id: {
            "item_id": item_id,
            "name": name,
            "status": "available",
            "checked_out_to": None,
        }
        for item_id, name in catalog.items()
    }
    ledger = data_dir / "events.jsonl"
    if ledger.exists():
        with ledger.open() as stream:
            for line in stream:
                event = json.loads(line)
                item = states[event["item_id"]]
                if event["action"] == "checkout":
                    item["status"] = "checked_out"
                    item["checked_out_to"] = event["person"]
                else:
                    item["status"] = "available"
                    item["checked_out_to"] = None
    return [states[key] for key in sorted(states)]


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
        import_events(args.upload, args.data_dir)
        print("Upload imported.")
    else:
        print(json.dumps(inventory(catalog, args.data_dir), indent=2))


if __name__ == "__main__":
    main()
