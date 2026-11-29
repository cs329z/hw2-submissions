import argparse
import json
import re
from pathlib import Path

from catalog.export import ORDERS, RELATIONS, review_filters, select_products
from catalog.pagination import MAX_RANK, rank_bound, unique_keys
from catalog.store import Catalog


def parse_page_size(value: str) -> int:
    if not re.fullmatch(r"[0-9]+", value) or not (digits := value.lstrip("0")):
        raise argparse.ArgumentTypeError("page size must be a positive decimal integer")
    return rank_bound(digits)


def load_cursors(filename: str, scope: tuple) -> dict[str, list | None]:
    try:
        values = json.loads(Path(filename).read_text(encoding="utf-8"), object_pairs_hook=unique_keys)
        if not isinstance(values, dict):
            raise ValueError("expected a JSON object")
        cursors = {}
        for product_id, token in values.items():
            if not re.fullmatch(r"[1-9][0-9]*", product_id):
                raise ValueError(f"invalid product ID {product_id!r}")
            if token is None:
                cursors[product_id] = None
                continue
            decoded = json.loads(token) if isinstance(token, str) else None
            if not isinstance(decoded, list) or len(decoded) != 5:
                raise ValueError(f"invalid cursor for product {product_id}")
            token_product, token_scope, rating, date, review_id = decoded
            if (token_product != product_id or token_scope != list(scope)
                    or type(rating) is not int or not 1 <= rating <= 5
                    or not isinstance(date, str) or type(review_id) is not int
                    or not -MAX_RANK - 1 <= review_id <= MAX_RANK):
                raise ValueError(f"invalid cursor for product {product_id} or export settings")
            cursors[product_id] = [rating, date, review_id]
        return cursors
    except (OSError, ValueError, RecursionError) as error:
        raise argparse.ArgumentTypeError(f"cannot read review cursors: {error}") from error


def export_with_cursors(catalog: Catalog, page_size: int, cursors: dict[str, list | None], *,
                        category: str | None, relation: str, order: str, status: str,
                        minimum_rating: int) -> list[dict]:
    products = select_products(catalog, category)
    for product in products.values():
        product["next_review_cursor"] = None

    requested = {str(product_id): cursors.get(str(product_id), [None, None, None])
                 for product_id in products if cursors.get(str(product_id), True) is not None}
    if not requested:
        return list(products.values())

    relation_sql, product_column = RELATIONS[relation]
    condition, parameters = review_filters(status, minimum_rating)
    after_date = "(r.created_at < q.last_date OR (r.created_at = q.last_date AND r.id > q.last_id))"
    after_cursor = (f"(r.rating < q.last_rating OR (r.rating = q.last_rating AND {after_date}))"
                    if order == "highest" else after_date)
    rows = catalog.select(
        f"""
        WITH requested AS (
            SELECT CAST(key AS INTEGER) AS product_id, json_extract(value, '$[0]') AS last_rating,
                   json_extract(value, '$[1]') AS last_date, json_extract(value, '$[2]') AS last_id
            FROM json_each(?)
        ), ranked AS (
            SELECT q.product_id, r.id, r.title, r.rating, r.created_at,
                   ROW_NUMBER() OVER (PARTITION BY q.product_id ORDER BY {ORDERS[order]}) AS position,
                   COUNT(*) OVER (PARTITION BY q.product_id) AS remaining
            FROM {relation_sql} JOIN requested AS q ON q.product_id = {product_column}
            WHERE ({condition}) AND (q.last_id IS NULL OR {after_cursor})
        )
        SELECT product_id, id, title, rating, created_at, (position = ? AND remaining > ?) AS has_more
        FROM ranked WHERE position <= ? ORDER BY product_id, position
        """,
        (json.dumps(requested), *parameters, page_size, page_size, page_size),
    )
    scope = (relation, order, status, minimum_rating)
    for row in rows:
        review = dict(row)
        product = products[review.pop("product_id")]
        if review.pop("has_more"):
            product["next_review_cursor"] = json.dumps(
                [str(product["id"]), scope, review["rating"], review["created_at"], review["id"]],
                separators=(",", ":"),
            )
        product["reviews"].append(review)
    return list(products.values())
