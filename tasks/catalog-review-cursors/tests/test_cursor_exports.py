import json
import sqlite3
from contextlib import closing

from test_slice_exports import ExportFixtureCase, Fixture, Product, Review


class CursorTests(ExportFixtureCase):
    def check_page(self, fixture, size, *, cursors=None, boundaries=None, category=None,
                   relation="owned", order="newest", status="published", minimum_rating=1):
        flags = ["--review-page-size", str(size), "--relation", relation, "--order", order,
                 "--status", status, "--minimum-rating", str(minimum_rating)]
        if category is not None:
            flags += ["--category", category]
        if cursors is not None:
            self.override_file.write_text(json.dumps(cursors), encoding="utf-8")
            flags += ["--review-cursors", str(self.override_file)]

        def sort_key(review):
            prefix = (-review["rating"],) if order == "highest" else ()
            day = -int(review["created_at"].replace("-", ""))
            return (*prefix, day, review["id"])

        expected = fixture.expected(category=category, relation=relation, order=order, status=status,
                                    minimum_rating=minimum_rating, default=None, overrides={})
        next_boundaries = {}
        for product in expected:
            reviews = product["reviews"]
            product_id = product["id"]
            if boundaries is not None and product_id in boundaries:
                boundary = boundaries[product_id]
                reviews = [] if boundary is None else [review for review in reviews if sort_key(review) > boundary]
            product["reviews"] = reviews[:size]
            more = len(reviews) > size
            product["next_review_cursor"] = more
            next_boundaries[product_id] = sort_key(reviews[size - 1]) if more else None

        result = self.invoke(flags)
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        actual = json.loads(result.stdout)
        tokens = {}
        for product in actual:
            token = product["next_review_cursor"]
            self.assertTrue(token is None or isinstance(token, str) and token,
                            f"invalid next cursor for product {product['id']}")
            tokens[product["id"]] = token
            product["next_review_cursor"] = token is not None
        self.assertEqual(json.dumps(actual, sort_keys=True), json.dumps(expected, sort_keys=True))
        events = [json.loads(line) for line in self.log.read_text(encoding="utf-8").splitlines()]
        self.assertLessEqual(sum(event["reads"] for event in events), 2)
        budget = len(expected) + sum(len(product["reviews"]) for product in expected)
        self.assertLessEqual(sum(event["rows"] for event in events), budget)
        return tokens, next_boundaries

    def test_resume_after_deleting_boundary_and_inserting_on_both_sides(self):
        for order in ("newest", "highest"):
            with self.subTest(order=order):
                self.database.unlink(missing_ok=True)
                products = [Product(10, "Lamp", "home"), Product(20, "Desk", "home"),
                            Product(30, "Tent", "outdoor"), Product(40, "Complete", "home"),
                            Product(50, "Start fresh", "home")]
                reviews = [Review(review_id, 30, str(review_id), rating, f"2025-03-{day:02}", status)
                           for review_id, rating, day, status in [
                               (100, 5, 9, "published"), (104, 5, 8, "published"),
                               (106, 5, 8, "published"), (108, 5, 8, "published"),
                               (109, 5, 7, "published"), (110, 4, 9, "published"),
                               (111, 3, 7, "published"), (112, 5, 10, "draft"),
                           ]]
                featured = {10: {100, 104, 106, 108, 109, 110, 111, 112},
                            20: {104, 106, 108, 109}, 30: {100, 108, 109}}
                options = dict(relation="featured", order=order, minimum_rating=4)
                fixture = Fixture(self.database, products, reviews, featured)
                tokens, bounds = self.check_page(fixture, 2, **options)
                self.assertIsNotNone(tokens[10])
                self.assertIsNotNone(tokens[20])

                # Delete each selected product's actual boundary. The reference retains its old sort keys.
                deleted = {bounds[10][-1], bounds[20][-1]}
                inserted = [Review(101, 30, "Before either boundary", 5, "2025-03-11", "published"),
                            Review(107, 30, "At the same date and rating", 5, "2025-03-08", "published"),
                            Review(120, 30, "After either boundary", 4, "2025-03-06", "published"),
                            Review(121, 30, "Below the filter", 3, "2025-03-06", "published")]
                with closing(sqlite3.connect(self.database)) as db, db:
                    db.executemany("DELETE FROM featured_reviews WHERE review_id = ?", [(key,) for key in deleted])
                    db.executemany("DELETE FROM reviews WHERE id = ?", [(key,) for key in deleted])
                    db.executemany("INSERT INTO reviews VALUES (?, ?, ?, ?, ?, ?)", inserted)
                    db.executemany("INSERT INTO featured_reviews VALUES (?, ?)",
                                   [(pid, review.id) for pid in (10, 20, 40, 50) for review in inserted])
                fixture.reviews = [review for review in reviews if review.id not in deleted] + inserted
                fixture.featured = {pid: ids - deleted for pid, ids in featured.items()}
                for pid in (10, 20, 40, 50):
                    fixture.featured.setdefault(pid, set()).update(review.id for review in inserted)

                # Narrow category, change page size, leave one product fresh, and retain a completed product.
                del tokens[50], bounds[50]
                tokens, bounds = self.check_page(fixture, 1, cursors=tokens, boundaries=bounds,
                                                 category="home", **options)
                self.check_page(fixture, 500, cursors=tokens, boundaries=bounds, category="home", **options)

    def test_many_owned_pages(self):
        fixture = Fixture.generated(self.database, 124, seed=611)
        options = dict(order="highest", status="all", minimum_rating=3)
        tokens, bounds = self.check_page(fixture, 3, **options)
        tokens, bounds = self.check_page(fixture, 4, cursors=tokens, boundaries=bounds, **options)
        self.check_page(fixture, 50, cursors=tokens, boundaries=bounds, **options)
        self.check_page(fixture, 2, category="unknown category")

    def test_exact_final_page_has_no_cursor_and_null_stays_complete(self):
        fixture = Fixture(self.database, [Product(10, "Lamp", "home")], [
            Review(review_id, 10, str(review_id), 5, "2025-03-08", "published")
            for review_id in (101, 102, 103, 104)
        ], {})
        tokens, bounds = self.check_page(fixture, 2)
        tokens, bounds = self.check_page(fixture, 2, cursors=tokens, boundaries=bounds)
        self.assertEqual(tokens, {10: None})
        self.check_page(fixture, 2, cursors=tokens, boundaries=bounds)

    def test_cursor_export_does_not_mix_states_across_a_commit(self):
        Fixture(self.database, [Product(10, "Old name", "home")], [
            Review(101, 10, "Old first review", 5, "2025-03-08", "published"),
            Review(102, 10, "Old second review", 4, "2025-03-07", "published"),
        ], {})
        script = self.case / "concurrent.sql"
        script.write_text("""
            BEGIN;
            UPDATE products SET name = 'New name' WHERE id = 10;
            DELETE FROM reviews WHERE product_id = 10;
            INSERT INTO reviews VALUES (103, 10, 'New review', 3, '2025-03-06', 'published');
            COMMIT;
        """, encoding="utf-8")
        with closing(sqlite3.connect(self.database)) as observer:
            self.assertEqual(observer.execute("PRAGMA journal_mode = WAL").fetchone(), ("wal",))
            result = self.invoke(["--review-page-size", "1"], extra_env={
                "CATALOG_SNAPSHOT_SCRIPT": str(script),
                "CATALOG_SNAPSHOT_DATABASE": str(self.database),
            })
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        outcome = script.with_suffix(".outcome").read_text(encoding="utf-8")
        self.assertIn(outcome, ("committed", "blocked"))
        actual = json.loads(result.stdout)
        self.assertEqual(len(actual), 1)
        cursor = actual[0]["next_review_cursor"]
        self.assertTrue(cursor is None or isinstance(cursor, str) and cursor)
        actual[0]["next_review_cursor"] = cursor is not None
        old = {"id": 10, "name": "Old name", "category": "home", "next_review_cursor": True,
               "reviews": [{"id": 101, "title": "Old first review", "rating": 5, "created_at": "2025-03-08"}]}
        new = {"id": 10, "name": "New name", "category": "home", "next_review_cursor": False,
               "reviews": [{"id": 103, "title": "New review", "rating": 3, "created_at": "2025-03-06"}]}
        allowed = ([old], [new]) if outcome == "committed" else ([old],)
        self.assertIn(actual, allowed, "export mixed values from before and after the writer committed")
        events = [json.loads(line) for line in self.log.read_text(encoding="utf-8").splitlines()]
        self.assertLessEqual(sum(event["reads"] for event in events), 2)
        self.assertLessEqual(sum(event["rows"] for event in events), 2)

    def test_rejects_wrong_product_or_export_settings(self):
        fixture = Fixture.generated(self.database, 12, seed=823)
        tokens, _ = self.check_page(fixture, 1)
        product_id, token = next((pid, token) for pid, token in tokens.items() if token is not None)
        flags = ["--review-page-size", "1", "--review-cursors", str(self.override_file)]
        for overrides, extra in [({product_id + 1: token}, []), ({product_id: token}, ["--order", "highest"]),
                                 ({product_id: token}, ["--relation", "featured"]),
                                 ({product_id: token}, ["--status", "all"]),
                                 ({product_id: token}, ["--minimum-rating", "2"])]:
            with self.subTest(overrides=overrides, flags=extra):
                self.override_file.write_text(json.dumps(overrides), encoding="utf-8")
                self.check_rejected(flags + extra)

    def test_rejects_invalid_flags_and_cursor_files(self):
        Fixture.generated(self.database, 7, seed=919)
        cursor_file = ["--review-cursors", str(self.override_file)]
        page = ["--review-page-size", "2"]
        valid_file = "{}"
        self.override_file.write_text(valid_file, encoding="utf-8")
        for flags in (cursor_file, page + ["--review-slice", "0:1"],
                      page + ["--review-slices", str(self.override_file)]):
            self.check_rejected(flags)
        for size in ("0", "-1", "1.5", "x", " 2"):
            self.check_rejected([f"--review-page-size={size}"])
        self.override_file.unlink()
        self.check_rejected(page + cursor_file)
        for sample in (b"[", b"[]", b'{"0":null}', b'{"016":null}', b'{"16":null,"16":null}',
                       b'{"16":false}', b'{"16":""}', b'{"16":"\xff"}'):
            with self.subTest(sample=sample):
                self.override_file.write_bytes(sample)
                self.check_rejected(page + cursor_file)
