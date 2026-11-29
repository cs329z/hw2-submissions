import argparse
import json
import sqlite3

from catalog.cli import export_parser
from catalog.cursors import export_with_cursors, load_cursors, parse_page_size
from catalog.export import export_products
from catalog.pagination import export_pages, load_slices, parse_slice
from catalog.store import Catalog


def main():
    parser = argparse.ArgumentParser(prog="python -m catalog")
    export = export_parser(parser.add_subparsers(dest="command", required=True))
    export.add_argument("--review-slice", type=parse_slice)
    export.add_argument("--review-slices", type=load_slices)
    export.add_argument("--review-page-size", type=parse_page_size)
    export.add_argument("--review-cursors")
    args = parser.parse_args()
    sliced = args.review_slice is not None or args.review_slices is not None
    if args.review_cursors is not None and args.review_page_size is None:
        parser.error("--review-cursors requires --review-page-size")
    if args.review_page_size is not None and sliced:
        parser.error("cursor and slice pagination cannot be combined")

    options = {
        "category": args.category, "relation": args.relation, "order": args.order,
        "status": args.status, "minimum_rating": args.minimum_rating,
    }
    try:
        with Catalog(args.database) as catalog:
            if args.review_page_size is not None:
                scope = (args.relation, args.order, args.status, args.minimum_rating)
                cursors = {} if args.review_cursors is None else load_cursors(args.review_cursors, scope)
                products = export_with_cursors(catalog, args.review_page_size, cursors, **options)
            elif sliced:
                products = export_pages(catalog, args.review_slice, args.review_slices or {}, **options)
            else:
                products = export_products(catalog, **options)
    except (argparse.ArgumentTypeError, OSError, sqlite3.Error) as error:
        parser.exit(1, f"Catalog export failed: {error}\n")
    print(json.dumps(products, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
