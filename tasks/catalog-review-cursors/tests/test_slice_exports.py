"""Black-box checks for the export CLI and its database read budget."""

import json
import os
import random
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from collections import defaultdict
from contextlib import closing
from pathlib import Path
from typing import NamedTuple

APP = Path(os.environ.get("CATALOG_APP", "/app"))
TRUSTED = Path(os.environ.get("CATALOG_TRUSTED", "/opt/catalog-fixtures"))
OBSERVER = Path(__file__).resolve().with_name("observe_sqlite")


class Product(NamedTuple):
    id: int
    name: str
    category: str


class Review(NamedTuple):
    id: int
    product_id: int
    title: str
    rating: int
    created_at: str
    status: str


class Fixture:
    def __init__(self, path: Path, products: list[Product], reviews: list[Review],
                 featured: dict[int, set[int]], *, seed: int = 0):
        self.products = sorted(products, key=lambda product: product.id)
        self.reviews = reviews
        self.featured = featured
        rng = random.Random(seed)
        new_products = self.products.copy()
        new_reviews = reviews.copy()
        rng.shuffle(new_products)
        rng.shuffle(new_reviews)
        with closing(sqlite3.connect(path)) as connection, connection:
            connection.executescript((TRUSTED / "schema.sql").read_text(encoding="utf-8"))
            connection.executemany("INSERT INTO products VALUES (?, ?, ?)", new_products)
            connection.executemany("INSERT INTO reviews VALUES (?, ?, ?, ?, ?, ?)", new_reviews)
            connection.executemany("INSERT INTO featured_reviews VALUES (?, ?)", [
                (product_id, review_id)
                for product_id, ids in featured.items()
                for review_id in sorted(ids)
            ])

    @classmethod
    def generated(cls, path: Path, count: int, seed: int):
        rng = random.Random(seed)
        products = [
            Product(7 + 9 * index, f"Product {seed}-{index}", "home" if index % 3 else "outdoor")
            for index in range(count)
        ]
        products.append(Product(5000, "Empty product", "home"))
        identifiers = list(range(1001, 1001 + 26 * count))
        rng.shuffle(identifiers)
        reviews = []
        for index, product in enumerate(products[:-1]):
            if index % 6 == 0:
                continue
            for ordinal in range(19 + index % 4):
                rating = 5 if ordinal < 7 else rng.randint(1, 5)
                day = 8 if ordinal < 7 else rng.randint(1, 12)
                status = "draft" if ordinal % 5 == 1 else "published"
                reviews.append(Review(
                    identifiers.pop(), product.id, f'Review "{ordinal}", café', rating,
                    f"2025-03-{day:02d}", status,
                ))

        review_ids = [review.id for review in reviews]
        shared = set(review_ids[:5])
        shared.update([review.id for review in reviews if review.status == "draft"][:6])
        featured = {
            product.id: shared | set(rng.sample(review_ids, min(len(review_ids), 23)))
            for index, product in enumerate(products[:-1]) if index % 7 != 0
        }
        return cls(path, products, reviews, featured, seed=seed)

    def expected(self, *, category, relation, order, status, minimum_rating, default, overrides):
        reviews_by_id = {review.id: review for review in self.reviews}
        owned = defaultdict(list)
        for review in self.reviews:
            owned[review.product_id].append(review)

        output = []
        for product in self.products:
            if category is not None and product.category != category:
                continue
            if relation == "owned":
                candidates = owned[product.id]
            else:
                candidates = [reviews_by_id[review_id] for review_id in self.featured.get(product.id, ())]
            eligible = [
                review for review in candidates
                if (status == "all" or review.status == status) and review.rating >= minimum_rating
            ]
            eligible.sort(key=lambda review: review.id)
            eligible.sort(key=lambda review: review.created_at, reverse=True)
            if order == "highest":
                eligible.sort(key=lambda review: review.rating, reverse=True)
            page = overrides.get(product.id, default)
            if page is not None:
                start, stop = page
                eligible = eligible[start:stop]
            output.append({
                **product._asdict(),
                "reviews": [{
                    "id": review.id, "title": review.title, "rating": review.rating,
                    "created_at": review.created_at,
                } for review in eligible],
            })
        return output


class ExportFixtureCase(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory(prefix="catalog-case-")
        self.addCleanup(workspace.cleanup)
        self.case = Path(workspace.name)
        self.database = self.case / "fixture café catalog.sqlite"
        self.log = self.case / "queries.jsonl"
        self.override_file = self.case / "review pages.json"

    def invoke(self, flags, *, extra_env=None):
        self.log.unlink(missing_ok=True)
        before = self.database.read_bytes()
        environment = {
            **os.environ,
            "CATALOG_SQLITE_OBSERVER": str(self.log),
            "PYTHONPATH": os.pathsep.join(filter(None, (str(OBSERVER), os.environ.get("PYTHONPATH")))),
            "PYTHONUTF8": "1",
            **(extra_env or {}),
        }
        result = subprocess.run(
            [sys.executable, "-m", "catalog", "export", "--database", str(self.database), *flags],
            cwd=APP, env=environment,
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=12,
        )
        self.assertEqual(self.database.read_bytes(), before, "export changed the input database")
        return result

    def check_export(self, fixture, *, category=None, relation="owned", order="newest", status="published",
                     minimum_rating=1, default=None, overrides=None):
        flags = []
        if category is not None:
            flags.extend(["--category", category])
        if relation != "owned":
            flags.extend(["--relation", relation])
        if order != "newest":
            flags.extend(["--order", order])
        if status != "published":
            flags.extend(["--status", status])
        if minimum_rating != 1:
            flags.extend(["--minimum-rating", str(minimum_rating)])
        if default is not None:
            flags.extend(["--review-slice", f"{default[0]}:{default[1]}"])
        if overrides is not None:
            self.override_file.write_text(json.dumps({
                str(product_id): f"{start}:{stop}" for product_id, (start, stop) in overrides.items()
            }), encoding="utf-8")
            flags.extend(["--review-slices", str(self.override_file)])

        expected = fixture.expected(category=category, relation=relation, order=order, status=status,
                                    minimum_rating=minimum_rating, default=default, overrides=overrides or {})
        result = self.invoke(flags)
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        actual = json.loads(result.stdout)
        self.assertEqual(json.dumps(actual, sort_keys=True), json.dumps(expected, sort_keys=True))
        self.assertTrue(self.log.is_file(), "no SQLite reads were observed for the export")
        events = [json.loads(line) for line in self.log.read_text(encoding="utf-8").splitlines()]
        reads = sum(event["reads"] for event in events)
        rows = sum(event["rows"] for event in events)
        self.assertGreaterEqual(reads, 1, "at least one read for the catalog")
        self.assertLessEqual(reads, 2, f"export issued {reads} SQLite reads")
        if default is not None or overrides is not None:
            budget = len(expected) + sum(len(product["reviews"]) for product in expected)
            self.assertLessEqual(rows, budget, f"export fetched {rows} rows, expected at most {budget}")
        return actual

    def check_rejected(self, flags):
        result = self.invoke(flags)
        self.assertNotEqual(result.returncode, 0, f"invalid arguments succeeded: {flags}")
        self.assertTrue((result.stderr + result.stdout).strip(), "provide a diagnostic for invalid input")


class ExportTests(ExportFixtureCase):
    def test_legacy_exports_keep_their_behavior(self):
        fixture = Fixture.generated(self.database, 9, seed=103)
        self.check_export(fixture)
        self.check_export(fixture, category="outdoor", relation="featured", order="highest",
                          status="all", minimum_rating=4)

    def test_default_applies_per_product_and_skips_unreturned_rows(self):
        fixture = Fixture.generated(self.database, 42, seed=211)
        self.check_export(fixture, default=(0, 2))

    def test_owned_offset_uses_filters_and_stable_sort_before_slicing(self):
        fixture = Fixture.generated(self.database, 17, seed=307)
        self.check_export(fixture, category="home", minimum_rating=4, status="published",
                          order="highest", default=(2, 5))

    def test_default_and_override_take_positions_in_filtered_sorted_lists(self):
        fixture = Fixture(self.database, [
            Product(10, "Desk lamp", "home"), Product(20, "Hall lamp", "home"),
            Product(30, "Camping lamp", "outdoor"), Product(40, "New lamp", "home"),
        ], [
            Review(101, 10, "Latest eligible", 4, "2025-03-12", "published"),
            Review(102, 10, "New draft", 5, "2025-03-15", "draft"),
            Review(103, 10, "New low rating", 2, "2025-03-16", "published"),
            Review(104, 10, "Older high rating", 5, "2025-03-07", "published"),
            Review(105, 10, "First tied review", 5, "2025-03-09", "published"),
            Review(106, 10, "Second tied review", 5, "2025-03-09", "published"),
            Review(107, 10, "Older eligible", 4, "2025-03-08", "published"),
            Review(200, 20, "Older high rating", 5, "2025-03-07", "published"),
            Review(202, 20, "Latest eligible", 4, "2025-03-12", "published"),
            Review(204, 20, "Newer high rating", 5, "2025-03-09", "published"),
            Review(205, 20, "New draft", 5, "2025-03-20", "draft"),
            Review(300, 30, "Different category", 5, "2025-03-30", "published"),
            Review(400, 40, "Below minimum rating", 3, "2025-03-20", "published"),
        ], {})
        cases = (
            ("newest", {10: [101, 105, 106, 107, 104], 20: [202, 204, 200], 40: []},
             {10: [105, 106], 20: [202], 40: []}),
            ("highest", {10: [105, 106, 104, 101, 107], 20: [204, 200, 202], 40: []},
             {10: [106, 104], 20: [204], 40: []}),
        )
        for order, full_ids, page_ids in cases:
            with self.subTest(order=order):
                options = {"category": "home", "minimum_rating": 4, "status": "published", "order": order}
                full = self.check_export(fixture, **options)
                pages = self.check_export(fixture, default=(1, 3), overrides={20: (0, 1)}, **options)
                self.assertEqual(self.review_ids(full), full_ids)
                self.assertEqual(self.review_ids(pages), page_ids)

    @staticmethod
    def review_ids(products):
        return {product["id"]: [review["id"] for review in product["reviews"]] for product in products}

    def test_featured_reviews_use_membership_and_rank_per_product(self):
        fixture = Fixture.generated(self.database, 23, seed=409)
        self.check_export(fixture, category="outdoor", relation="featured", order="highest",
                          status="all", minimum_rating=3, default=(1, 4))

    def test_default_and_overrides_combine_without_leaking_between_products(self):
        fixture = Fixture.generated(self.database, 21, seed=503)
        self.check_export(fixture, category="home", relation="featured", status="draft",
                          default=(0, 2), overrides={16: (2, 5), 25: (0, 0), 34: (1, 4), 99001: (2, 7)})

    def test_large_featured_export_with_mixed_pages_stays_within_read_budget(self):
        fixture = Fixture.generated(self.database, 825, seed=541)
        slices = ((0, 1), (2, 5), (1, 4), (0, 0), (50, 54))
        overrides = {
            product.id: slices[index % len(slices)]
            for index, product in enumerate(fixture.products)
            if index % 13 and product.id != 5000
        }
        overrides[99001] = (0, 1)
        self.check_export(fixture, category="home", relation="featured", order="highest",
                          status="published", minimum_rating=3, default=(1, 3), overrides=overrides)

    def test_overrides_without_default_leave_other_products_unbounded(self):
        fixture = Fixture.generated(self.database, 13, seed=607)
        self.check_export(fixture, order="highest", overrides={16: (1, 2), 25: (0, 0), 43: (200, 300)})

    def test_zero_width_out_of_range_and_empty_selection(self):
        fixture = Fixture.generated(self.database, 11, seed=709)
        self.check_export(fixture, relation="featured", default=(1, 1))
        self.check_export(fixture, default=(100, 105))
        self.check_export(fixture, category="no matching category", default=(0, 2))

    def test_shared_review_can_have_a_different_position_for_each_product(self):
        fixture = Fixture(self.database, [
            Product(10, "Desk lamp", "home"),
            Product(20, "Hall lamp", "home"),
            Product(30, "Camping lamp", "outdoor"),
            Product(40, "New lamp", "home"),
        ], [
            Review(105, 10, "Earlier ID wins", 5, "2025-03-08", "published"),
            Review(109, 30, "Shared review", 5, "2025-03-08", "published"),
            Review(111, 10, "New draft", 5, "2025-03-12", "draft"),
            Review(115, 20, "New low rating", 2, "2025-03-11", "published"),
        ], {10: {105, 109, 111, 115}, 20: {109, 111, 115}, 40: {111, 115}})
        self.check_export(fixture, category="home", relation="featured", minimum_rating=4,
                          default=(1, 2), overrides={20: (0, 1), 30: (0, 0)})

    def test_stop_beyond_available_reviews_keeps_short_pages(self):
        fixture = Fixture.generated(self.database, 15, seed=733)
        self.check_export(fixture, relation="featured", status="draft", minimum_rating=3,
                          default=(2, 200), overrides={16: (1, 200), 25: (0, 0)})

    def test_empty_override_file_works_with_or_without_default(self):
        fixture = Fixture.generated(self.database, 7, seed=757)
        self.check_export(fixture, relation="featured", overrides={})
        self.check_export(fixture, default=(1, 3), overrides={})

    def test_physically_empty_catalog_outputs_an_empty_list(self):
        fixture = Fixture(self.database, [], [], {})
        self.check_export(fixture, default=(0, 2), overrides={17: (1, 4)})

    def test_invalid_slices_explain_the_problem(self):
        Fixture.generated(self.database, 4, seed=811)
        for value in ("2:1", "-1:2", "0:", "0:1:3", "x:4", "1.0:3", " 0:2", "０:2"):
            with self.subTest(value=value):
                self.check_rejected([f"--review-slice={value}"])

    def test_invalid_override_files_explain_the_problem(self):
        Fixture.generated(self.database, 4, seed=911)
        self.check_rejected(["--review-slices", str(self.override_file)])
        for body in ('{', '[]', '{"016": "1:2"}', '{"16": [1, 2]}', '{"16": "3:1"}',
                     '{"16": "0:1", "16": "1:2"}', '{"99901": false}', '{"0": "0:1"}'):
            with self.subTest(body=body):
                self.override_file.write_text(body, encoding="utf-8")
                self.check_rejected(["--review-slices", str(self.override_file)])
        self.override_file.write_bytes(b'{"16":"\xff"}')
        self.check_rejected(["--review-slices", str(self.override_file)])


if __name__ == "__main__":
    unittest.main(verbosity=2)
