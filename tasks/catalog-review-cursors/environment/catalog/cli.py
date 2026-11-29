import argparse
import json
import sqlite3
from pathlib import Path

from catalog.export import export_products
from catalog.store import Catalog


def export_parser(commands):
    export = commands.add_parser("export", help="Export products and reviews as JSON")
    export.add_argument("--database", type=Path, required=True)
    export.add_argument("--category")
    export.add_argument("--relation", choices=("owned", "featured"), default="owned")
    export.add_argument("--order", choices=("newest", "highest"), default="newest")
    export.add_argument("--status", choices=("published", "draft", "all"), default="published")
    export.add_argument("--minimum-rating", type=int, choices=range(1, 6), default=1)
    return export


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m catalog")
    export_parser(parser.add_subparsers(dest="command", required=True))
    args = parser.parse_args()
    try:
        with Catalog(args.database) as catalog:
            products = export_products(
                catalog, category=args.category, relation=args.relation, order=args.order,
                status=args.status, minimum_rating=args.minimum_rating,
            )
    except (OSError, sqlite3.Error) as error:
        parser.exit(1, f"Catalog export failed: {error}\n")
    print(json.dumps(products, ensure_ascii=True))
    return 0
