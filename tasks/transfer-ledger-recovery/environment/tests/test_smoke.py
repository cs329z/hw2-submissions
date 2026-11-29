import tempfile
import unittest
from pathlib import Path
from ledger import Ledger


class SmokeTest(unittest.TestCase):
    def test_deposit_then_transfer(self):
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Ledger(Path(tmp) / 'ledger.db')
            ledger.ingest('b1', [{'id': 'd', 'kind': 'deposit', 'account': 'alice', 'seq': 1, 'amount': 10}])
            result = ledger.ingest('b2', [{'id': 't', 'kind': 'transfer', 'source': 'alice', 'target': 'bob',
                                         'source_seq': 2, 'target_seq': 1, 'amount': 7}])
            self.assertEqual(result, {'accounts': {'alice': {'balance': 3, 'seq': 2},
                                                 'bob': {'balance': 7, 'seq': 1}},
                                      'applied': ['d', 't'], 'pending': []})
            ledger.close()
