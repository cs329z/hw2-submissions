import json

from catalog.store import Catalog

RELATIONS = {
    "owned": ("reviews AS r", "r.product_id"),
    "featured": ("featured_reviews AS f JOIN reviews AS r ON r.id = f.review_id", "f.product_id"),
}
ORDERS = {
    "newest": "r.created_at DESC, r.id ASC",
    "highest": "r.rating DESC, r.created_at DESC, r.id ASC",
}


def review_filters(status: str, minimum_rating: int) -> tuple[str, tuple]:
    if status == "all":
        return "r.rating >= ?", (minimum_rating,)
    return "r.rating >= ? AND r.status = ?", (minimum_rating, status)


def select_products(catalog: Catalog, category: str | None) -> dict[int, dict]:
    selected = catalog.select(
        "SELECT id, name, category FROM products WHERE (? IS NULL OR category = ?) ORDER BY id",
        (category, category),
    )
    return {row["id"]: {**dict(row), "reviews": []} for row in selected}


def group_reviews(products: dict[int, dict], reviews) -> list[dict]:
    for row in reviews:
        review = dict(row)
        product = products[review.pop("selected_product")]
        product["reviews"].append(review)
    return list(products.values())


def export_products(catalog: Catalog, *, category: str | None, relation: str,
                    order: str, status: str, minimum_rating: int) -> list[dict]:
    products = select_products(catalog, category)
    if not products:
        return []

    relation_sql, product_id = RELATIONS[relation]
    condition, parameters = review_filters(status, minimum_rating)
    reviews = catalog.select(
        f"""
        SELECT {product_id} AS selected_product, r.id, r.title, r.rating, r.created_at
        FROM {relation_sql} JOIN json_each(?) AS requested ON requested.value = {product_id}
        WHERE {condition}
        ORDER BY selected_product, {ORDERS[order]}
        """,
        (json.dumps(list(products)), *parameters),
    )
    return group_reviews(products, reviews)
