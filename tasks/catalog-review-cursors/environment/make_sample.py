import sqlite3
from contextlib import closing
from pathlib import Path

root = Path("/app")
with closing(sqlite3.connect(root / "fixtures" / "sample.sqlite")) as db, db:
    db.executescript((root / "schema.sql").read_text(encoding="utf-8"))
    db.executemany("INSERT INTO products VALUES (?, ?, ?)", [
        (12, "Desk light", "home"), (28, "Glass carafe", "home"),
        (39, "Field notebook", "stationery"), (52, "New listing", "home"),
    ])
    db.executemany("INSERT INTO reviews VALUES (?, ?, ?, ?, ?, ?)", [
        (3, 12, "Warm light", 5, "2025-01-09", "published"),
        (5, 12, "Compact stand", 5, "2025-01-09", "published"),
        (7, 12, "Adjustable shade", 4, "2025-01-12", "published"),
        (9, 12, "Short cord", 2, "2025-01-13", "published"),
        (11, 12, "Assembly notes", 5, "2025-01-14", "draft"),
        (13, 28, "Easy to pour", 4, "2025-01-05", "published"),
        (15, 12, "Solid base", 5, "2025-01-06", "published"),
        (19, 28, "Fits the shelf", 3, "2025-01-07", "published"),
        (29, 39, "Smooth paper", 5, "2025-01-06", "published"),
    ])
    db.executemany("INSERT INTO featured_reviews VALUES (?, ?)", [
        (12, 3), (12, 13), (12, 29), (28, 5), (28, 11), (39, 29),
    ])
