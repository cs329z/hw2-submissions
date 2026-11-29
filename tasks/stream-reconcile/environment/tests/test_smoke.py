import sqlite3
import unittest
from reconcile import initialize, apply_batch, snapshot


class Smoke(unittest.TestCase):
    def test_reordered_delivery(self):
        with sqlite3.connect(':memory:') as conn:
            initialize(conn)
            events = [
                dict(event_id='new', sku='bolt', partition='east', offset=8,
                     version=2, kind='add', quantity=3),
                dict(event_id='old', sku='bolt', partition='east', offset=2,
                     version=1, kind='set', quantity=10),
            ]
            self.assertEqual(apply_batch(conn, events), {'accepted': 2, 'duplicates': 0})
            self.assertEqual(snapshot(conn), {'inventory': {'bolt': 13},
                                             'checkpoints': {'east': 8}})
