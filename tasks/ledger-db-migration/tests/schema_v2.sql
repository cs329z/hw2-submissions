-- Ledgerly v2 schema. Apply verbatim to a new, empty database.
PRAGMA foreign_keys = ON;

CREATE TABLE customers (
    id          INTEGER PRIMARY KEY,
    name        TEXT    NOT NULL,
    email       TEXT    NOT NULL UNIQUE,
    timezone    TEXT    NOT NULL,
    status      TEXT    NOT NULL CHECK (status IN ('active', 'inactive')),
    created_at  TEXT    NOT NULL  -- UTC, 'YYYY-MM-DDTHH:MM:SSZ'
);

CREATE TABLE invoices (
    id               INTEGER PRIMARY KEY,
    customer_id      INTEGER NOT NULL REFERENCES customers (id),
    number           TEXT    NOT NULL,  -- 'INV-000042'
    currency         TEXT    NOT NULL CHECK (currency IN ('USD', 'EUR', 'GBP', 'JPY', 'KWD', 'BHD')),
    issued_on        TEXT    NOT NULL,  -- 'YYYY-MM-DD'
    due_on           TEXT    NOT NULL,  -- 'YYYY-MM-DD'
    status           TEXT    NOT NULL CHECK (status IN ('open', 'paid', 'void')),
    subtotal_minor   INTEGER NOT NULL,
    tax_minor        INTEGER NOT NULL,
    total_minor      INTEGER NOT NULL,  -- subtotal_minor + tax_minor
    credited_minor   INTEGER NOT NULL,
    paid_minor       INTEGER NOT NULL,
    total_usd_minor  INTEGER            -- NULL when no exchange rate applies
);

CREATE TABLE invoice_lines (
    id            INTEGER PRIMARY KEY,
    invoice_id    INTEGER NOT NULL REFERENCES invoices (id),
    description   TEXT    NOT NULL,
    amount_minor  INTEGER NOT NULL,
    tax_rate_bp   INTEGER NOT NULL  -- basis points: 7.5% -> 750
);

CREATE TABLE payments (
    id              INTEGER PRIMARY KEY,
    customer_id     INTEGER NOT NULL REFERENCES customers (id),
    invoice_id      INTEGER REFERENCES invoices (id),  -- NULL for unreferenced payments
    currency        TEXT    NOT NULL CHECK (currency IN ('USD', 'EUR', 'GBP', 'JPY', 'KWD', 'BHD')),
    amount_minor    INTEGER NOT NULL,
    refunded_minor  INTEGER NOT NULL,
    received_at     TEXT    NOT NULL,  -- UTC, 'YYYY-MM-DDTHH:MM:SSZ'
    method          TEXT    NOT NULL CHECK (method IN ('card', 'ach', 'wire', 'check'))
);

CREATE TABLE refunds (
    id            INTEGER PRIMARY KEY,
    payment_id    INTEGER NOT NULL REFERENCES payments (id),
    amount_minor  INTEGER NOT NULL CHECK (amount_minor > 0),
    refunded_at   TEXT    NOT NULL  -- UTC, 'YYYY-MM-DDTHH:MM:SSZ'
);

CREATE TABLE credit_notes (
    id            INTEGER PRIMARY KEY,
    invoice_id    INTEGER NOT NULL REFERENCES invoices (id),
    customer_id   INTEGER NOT NULL REFERENCES customers (id),
    currency      TEXT    NOT NULL CHECK (currency IN ('USD', 'EUR', 'GBP', 'JPY', 'KWD', 'BHD')),
    amount_minor  INTEGER NOT NULL CHECK (amount_minor > 0),
    issued_on     TEXT    NOT NULL  -- 'YYYY-MM-DD'
);

CREATE TABLE payment_allocations (
    payment_id    INTEGER NOT NULL REFERENCES payments (id),
    invoice_id    INTEGER NOT NULL REFERENCES invoices (id),
    amount_minor  INTEGER NOT NULL CHECK (amount_minor > 0),
    PRIMARY KEY (payment_id, invoice_id)
);

CREATE TABLE customer_credits (
    customer_id   INTEGER NOT NULL REFERENCES customers (id),
    currency      TEXT    NOT NULL CHECK (currency IN ('USD', 'EUR', 'GBP', 'JPY', 'KWD', 'BHD')),
    amount_minor  INTEGER NOT NULL CHECK (amount_minor > 0),
    PRIMARY KEY (customer_id, currency)
);

CREATE TABLE migration_issues (
    entity     TEXT    NOT NULL CHECK (entity IN ('customer', 'invoice', 'invoice_line', 'payment',
                                                  'refund', 'credit_note')),
    entity_id  INTEGER NOT NULL,
    code       TEXT    NOT NULL,
    PRIMARY KEY (entity, entity_id, code)
);
