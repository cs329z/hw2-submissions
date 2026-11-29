import argparse
import json
import sqlite3

from catalog.cli import export_parser
from catalog.export import export_products
from catalog.pagination import export_pages, load_slices, parse_slice
from catalog.store import Catalog


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m catalog")
    export = export_parser(parser.add_subparsers(dest="command", required=True))
    export.add_argument("--review-slice", type=parse_slice)
    export.add_argument("--review-slices", type=load_slices)
    args = parser.parse_args()
    options = {
        "category": args.category,
        "relation": args.relation,
        "order": args.order,
        "status": args.status,
        "minimum_rating": args.minimum_rating,
    }
    try:
        with Catalog(args.database) as catalog:
            if args.review_slice is None and args.review_slices is None:
                products = export_products(catalog, **options)
            else:
                products = export_pages(catalog, args.review_slice, args.review_slices or {}, **options)
    except (OSError, sqlite3.Error) as error:
        parser.exit(1, f"Catalog export failed: {error}\n")
    print(json.dumps(products, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
