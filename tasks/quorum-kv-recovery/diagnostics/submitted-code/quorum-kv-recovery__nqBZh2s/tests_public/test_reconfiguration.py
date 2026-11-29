"""Public observable migration examples; no private verifier imports."""
import unittest
from pathlib import Path
from quorum.runtime import Simulation
from quorum.client import Client


class ReconfigurationTests(unittest.TestCase):
    def setUp(self):
        self.sim = Simulation(Path(__file__).resolve().parents[1], list('abcde'), initial_voters=list('abc'))
        self.sim.start_all()
        self.client = Client(self.sim)
        self.client.settle(35)

    def tearDown(self):
        self.sim.close()

    def test_new_majority_serves_without_old_members(self):
        self.assertEqual(self.client.request({'request_id': 'write', 'op': 'put', 'key': 'x', 'value': 'A'}), {'old': None})
        self.assertEqual(self.client.request({'request_id': 'change', 'op': 'reconfigure', 'voters': list('edc')}), {'voters': list('cde')})
        for node in 'abc':
            self.sim.stop(node)
        self.assertEqual(self.client.request({'request_id': 'read', 'op': 'get', 'key': 'x'}, list('de')), {'value': 'A'})

    def test_historical_change_does_not_reactivate_old_set(self):
        first = {'request_id': 'R1', 'op': 'reconfigure', 'voters': list('cde')}
        self.assertEqual(self.client.request(first), {'voters': list('cde')})
        self.assertEqual(self.client.request({'request_id': 'R2', 'op': 'reconfigure', 'voters': list('abd')}), {'voters': list('abd')})
        for node in 'cde':
            self.sim.stop(node)
        self.assertEqual(self.client.request(first, list('ab')), {'voters': list('cde')})
        self.assertEqual(self.client.request({'request_id': 'write', 'op': 'put', 'key': 'x', 'value': 'B'}, list('ab')), {'old': None})


if __name__ == '__main__':
    unittest.main()
