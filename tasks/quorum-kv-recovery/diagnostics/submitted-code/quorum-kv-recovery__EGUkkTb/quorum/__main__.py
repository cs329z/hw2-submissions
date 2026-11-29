"""Small local service demo, including a full-cluster restart."""
import json
from pathlib import Path
from .runtime import Simulation
from .client import Client

with Simulation(Path(__file__).resolve().parents[1]) as sim:
    sim.start_all()
    client = Client(sim)
    client.settle()
    result = client.request({'request_id': 'demo-write', 'op': 'put', 'key': 'example', 'value': 'saved'})
    print(json.dumps({'write': result}))
    for node in list(sim.workers):
        sim.stop(node)
    sim.start_all()
    client.settle()
    result = client.request({'request_id': 'demo-read', 'op': 'get', 'key': 'example'})
    print(json.dumps({'read_after_restart': result}))
    assert result == {'value': 'saved'}
