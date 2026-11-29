PRAGMA foreign_keys = ON;

CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL
);

CREATE TABLE reviews (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id),
    title TEXT NOT NULL,
    rating INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    created_at TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('published', 'draft'))
);

CREATE TABLE featured_reviews (
    product_id INTEGER NOT NULL REFERENCES products(id),
    review_id INTEGER NOT NULL REFERENCES reviews(id),
    PRIMARY KEY (product_id, review_id)
);

CREATE INDEX reviews_by_product ON reviews(product_id);
