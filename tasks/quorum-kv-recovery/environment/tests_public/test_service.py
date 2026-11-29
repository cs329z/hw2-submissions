"""Small public behavior checks; additional schedules are used by the grader."""
from pathlib import Path
import unittest
from quorum.client import Client
from quorum.runtime import Simulation


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.sim = Simulation(Path(__file__).resolve().parents[1])
        self.sim.start_all()
        self.client = Client(self.sim)
        self.client.settle()

    def tearDown(self):
        self.sim.close()

    def put(self, identity='write', value='A', targets=None):
        return self.client.request({'request_id': identity, 'op': 'put', 'key': 'x', 'value': value}, targets)

    def get(self):
        return self.client.request({'request_id': 'read', 'op': 'get', 'key': 'x'})

    def test_read_write(self):
        self.assertEqual(self.put(), {'old': None})
        self.assertEqual(self.get(), {'value': 'A'})

    def test_restart(self):
        self.put()
        for node in list(self.sim.workers):
            self.sim.stop(node)
        self.sim.start_all()
        self.client.settle()
        self.assertEqual(self.get(), {'value': 'A'})

    def test_retry_preserves_original_result(self):
        self.assertEqual(self.put(), {'old': None})
        self.assertEqual(self.put('later', 'B'), {'old': 'A'})
        self.assertEqual(self.put(), {'old': None})
        self.assertEqual(self.get(), {'value': 'B'})

    def test_majority_survives_missing_node(self):
        self.put()
        self.sim.stop('a')
        self.client.settle()
        self.assertEqual(self.put('after-failure', 'B', ['b', 'c']), {'old': 'A'})

    def test_isolated_node_cannot_serve_new_stale_read(self):
        self.put()
        self.sim.blocked = {('a', n) for n in ['b', 'c']} | {(n, 'a') for n in ['b', 'c']}
        self.client.settle(40)
        self.assertEqual(self.put('majority', 'B', ['b', 'c']), {'old': 'A'})
        call = self.sim.invoke('a', {'request_id': 'new-isolated-read', 'op': 'get', 'key': 'x'})
        self.client.settle(10)
        self.assertNotIn(call, self.sim.call_results)

    def test_heal_restores_service(self):
        self.sim.stop('a')
        self.sim.stop('b')
        self.sim.invoke('c', {'request_id': 'uncertain', 'op': 'put', 'key': 'x', 'value': 'A'})
        self.client.settle(10)
        self.assertNotIn('uncertain', self.sim.results)
        self.sim.start('a')
        self.sim.start('b')
        self.client.settle(40)
        self.put('uncertain', 'A')
        self.assertEqual(self.get(), {'value': 'A'})


if __name__ == '__main__':
    unittest.main()
