import sqlite3


def connect(path):
    db = sqlite3.connect(path, timeout=10)
    db.execute('CREATE TABLE IF NOT EXISTS batches (id TEXT PRIMARY KEY, payload TEXT)')
    db.commit()
    return db
