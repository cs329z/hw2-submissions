import argparse
import json
import re
from pathlib import Path

from catalog.export import ORDERS, RELATIONS, group_reviews, review_filters, select_products
from catalog.store import Catalog

Slice = tuple[int, int]
MAX_RANK = (1 << 63) - 1


def rank_bound(digits: str) -> int:
    limit = str(MAX_RANK)
    if (len(digits), digits) >= (len(limit), limit):
        return MAX_RANK
    return int(digits)


def parse_slice(value: str) -> Slice:
    match = re.fullmatch(r"([0-9]+):([0-9]+)", value)
    if not match:
        raise argparse.ArgumentTypeError("review slice must be START:STOP with nonnegative integers")
    start, stop = (digits.lstrip("0") or "0" for digits in match.groups())
    if (len(start), start) > (len(stop), stop):
        raise argparse.ArgumentTypeError("review slice start must not exceed stop")
    return rank_bound(start), rank_bound(stop)


def load_slices(filename: str) -> dict[str, Slice]:
    try:
        values = json.loads(Path(filename).read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
    except (OSError, ValueError) as error:
        raise argparse.ArgumentTypeError(f"cannot read review slices: {error}") from error
    if not isinstance(values, dict):
        raise argparse.ArgumentTypeError("review slices must be a JSON object")

    result = {}
    for product_id, value in values.items():
        if not re.fullmatch(r"[1-9][0-9]*", product_id) or not isinstance(value, str):
            raise argparse.ArgumentTypeError("review slices must map positive product IDs to slice strings")
        try:
            result[product_id] = parse_slice(value)
        except argparse.ArgumentTypeError as error:
            raise argparse.ArgumentTypeError(f"product {product_id}: {error}") from error
    return result


def unique_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    values = {}
    for key, value in pairs:
        if key in values:
            raise ValueError(f"duplicate product ID {key!r}")
        values[key] = value
    return values


def export_pages(catalog: Catalog, default: Slice | None, overrides: dict[str, Slice], *,
                 category: str | None, relation: str, order: str, status: str,
                 minimum_rating: int) -> list[dict]:
    products = select_products(catalog, category)
    if not products:
        return []

    ranges = {
        str(product_id): overrides.get(str(product_id), default or (None, None))
        for product_id in products
    }
    relation_sql, product_id = RELATIONS[relation]
    condition, parameters = review_filters(status, minimum_rating)
    reviews = catalog.select(
        f"""
        WITH requested AS (
            SELECT CAST(key AS INTEGER) AS product_id,
                   json_extract(value, '$[0]') AS start_at,
                   json_extract(value, '$[1]') AS stop_at
            FROM json_each(?)
        ), ranked AS (
            SELECT request.product_id AS selected_product, r.id, r.title, r.rating, r.created_at,
                   request.start_at, request.stop_at,
                   ROW_NUMBER() OVER (PARTITION BY request.product_id ORDER BY {ORDERS[order]}) AS row_index
            FROM {relation_sql} JOIN requested AS request ON request.product_id = {product_id}
            WHERE {condition}
        )
        SELECT selected_product, id, title, rating, created_at
        FROM ranked
        WHERE start_at IS NULL OR (row_index > start_at AND row_index <= stop_at)
        ORDER BY selected_product, row_index
        """,
        (json.dumps(ranges), *parameters),
    )
    return group_reviews(products, reviews)
