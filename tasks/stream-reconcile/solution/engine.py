from contextlib import contextmanager
from .schema import V1_SCHEMA

FIELDS = ('event_id', 'sku', 'partition', 'offset', 'version', 'kind', 'quantity')


@contextmanager
def atomic(conn):
    conn.execute('SAVEPOINT reconcile_batch')
    try:
        yield
    except BaseException:
        conn.execute('ROLLBACK TO reconcile_batch')
        conn.execute('RELEASE reconcile_batch')
        raise
    else:
        conn.execute('RELEASE reconcile_batch')


def rebuild(conn):
    inventory = {}
    for sku, kind, quantity in conn.execute(
            'SELECT sku, kind, quantity FROM events ORDER BY version, event_id'):
        if kind == 'delete':
            inventory.pop(sku, None)
        elif kind == 'set':
            inventory[sku] = quantity
        else:
            inventory[sku] = inventory.get(sku, 0) + quantity
    conn.execute('DELETE FROM inventory')
    conn.executemany('INSERT INTO inventory VALUES (?, ?)', inventory.items())


def initialize(conn):
    with atomic(conn):
        for statement in V1_SCHEMA.split(';'):
            if statement.strip():
                conn.execute(statement)
        conn.execute('CREATE UNIQUE INDEX IF NOT EXISTS event_position ON events(partition, offset)')
        rebuild(conn)


def validate(event):
    if not isinstance(event, dict):
        raise ValueError('event must be a dictionary')
    try:
        row = tuple(event[k] for k in FIELDS)
    except KeyError as exc:
        raise ValueError('missing field') from exc
    for k in ('event_id', 'sku', 'partition'):
        if not isinstance(event[k], str) or not event[k]:
            raise ValueError('invalid string field: ' + k)
    for k in ('offset', 'version'):
        if type(event[k]) is not int or not 0 <= event[k] < 2**31:
            raise ValueError('invalid integer field: ' + k)
    if event['kind'] not in ('set', 'add', 'delete'):
        raise ValueError('invalid kind')
    if event['kind'] == 'delete':
        if event['quantity'] is not None:
            raise ValueError('delete quantity must be null')
    elif type(event['quantity']) is not int or not -(2**31) <= event['quantity'] < 2**31:
        raise ValueError('invalid quantity')
    return row


def apply_batch(conn, events):
    accepted = duplicates = 0
    with atomic(conn):
        for event in events:
            row = validate(event)
            old = conn.execute('SELECT event_id, sku, partition, offset, version, kind, quantity '
                               'FROM events WHERE event_id=?', (row[0],)).fetchone()
            if old is not None:
                if tuple(old) != row:
                    raise ValueError('event ID reused with different content')
                duplicates += 1
                continue
            if conn.execute('SELECT 1 FROM events WHERE partition=? AND offset=?',
                            (row[2], row[3])).fetchone():
                raise ValueError('stream position reused')
            conn.execute('INSERT INTO events VALUES (?, ?, ?, ?, ?, ?, ?)', row)
            conn.execute('INSERT INTO checkpoints VALUES (?, ?) ON CONFLICT(partition) '
                         'DO UPDATE SET offset=max(offset, excluded.offset)', (row[2], row[3]))
            accepted += 1
        rebuild(conn)
    return {'accepted': accepted, 'duplicates': duplicates}


def snapshot(conn):
    return {'inventory': dict(conn.execute('SELECT sku, quantity FROM inventory')),
            'checkpoints': dict(conn.execute('SELECT partition, offset FROM checkpoints'))}
