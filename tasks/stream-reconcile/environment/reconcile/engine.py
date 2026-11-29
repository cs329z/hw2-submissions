from .schema import V1_SCHEMA


def initialize(conn):
    conn.executescript(V1_SCHEMA)


def apply_batch(conn, events):
    accepted = duplicates = 0
    for event in events:
        prior = conn.execute('SELECT offset FROM checkpoints WHERE partition=?',
                             (event['partition'],)).fetchone()
        if prior and event['offset'] <= prior[0]:
            duplicates += 1
            continue
        conn.execute('INSERT OR REPLACE INTO events VALUES (?, ?, ?, ?, ?, ?, ?)',
                     tuple(event[k] for k in ('event_id', 'sku', 'partition', 'offset',
                                              'version', 'kind', 'quantity')))
        current = conn.execute('SELECT quantity FROM inventory WHERE sku=?',
                               (event['sku'],)).fetchone()
        quantity = current[0] if current else 0
        if event['kind'] == 'delete':
            conn.execute('DELETE FROM inventory WHERE sku=?', (event['sku'],))
        else:
            quantity = event['quantity'] if event['kind'] == 'set' else quantity + event['quantity']
            conn.execute('INSERT OR REPLACE INTO inventory VALUES (?, ?)', (event['sku'], quantity))
        conn.execute('INSERT OR REPLACE INTO checkpoints VALUES (?, ?)',
                     (event['partition'], event['offset']))
        conn.commit()
        accepted += 1
    return {'accepted': accepted, 'duplicates': duplicates}


def snapshot(conn):
    return {'inventory': dict(conn.execute('SELECT sku, quantity FROM inventory')),
            'checkpoints': dict(conn.execute('SELECT partition, offset FROM checkpoints'))}
