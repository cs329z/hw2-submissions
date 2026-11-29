"""Deterministic event/effect driver; opaque peer messages, separate node disks.

The private verifier supplies its own copies of this driver and worker.
Designed for Linux pipes; no network, clock sleeps or shared protocol storage.
"""
from copy import deepcopy
import json
from pathlib import Path
import selectors
import subprocess
import sys
import tempfile


class Worker:
    def __init__(self, app, entrypoint):
        self.errors = tempfile.TemporaryFile(mode='w+t', encoding='utf-8')
        self.process = subprocess.Popen([sys.executable, '-I', str(entrypoint), '--app', str(app)],
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=self.errors, text=True, encoding='utf-8', bufsize=1)
        self.selector = selectors.DefaultSelector()
        self.selector.register(self.process.stdout, selectors.EVENT_READ)

    def call(self, value):
        self.process.stdin.write(json.dumps(value) + '\n')
        self.process.stdin.flush()
        assert self.selector.select(timeout=5), 'protocol handler did not return within five seconds'
        line = self.process.stdout.readline()
        assert line, 'protocol worker exited without a response'
        output = json.loads(line)
        assert 'worker_error' not in output, output.get('worker_error')
        return output['result']

    def close(self):
        if self.process.poll() is None:
            self.process.kill()
        self.process.communicate(timeout=5)
        self.selector.close()
        self.errors.close()


class Simulation:
    def __init__(self, app, members=('a', 'b', 'c'), *, seed=0, worker=None, initial_voters=None):
        self.app = Path(app).resolve()
        self.members = list(members)
        assert len(set(self.members)) == len(self.members)
        self.entrypoint = worker or Path(__file__).with_name('worker.py')
        self.seed = seed
        self.initial_voters = sorted(initial_voters or self.members)
        assert set(self.initial_voters) <= set(self.members)
        self.disk = {n: {} for n in self.members}
        self.memory = {n: {} for n in self.members}
        self.workers = {}
        self.network = []
        self.replies = []
        self.trace = []
        self.histories = {}
        self.calls = {}
        self.call_results = {}
        self.results = {}
        self.blocked = set()
        self.serial = 0

    def record(self, kind, **values):
        self.serial += 1
        self.trace.append({'index': self.serial, 'kind': kind, **deepcopy(values)})
        return self.serial

    def start(self, node):
        assert node not in self.workers
        self.workers[node] = Worker(self.app, self.entrypoint)
        self.memory[node] = {}
        self.step(node, {'type': 'boot', 'election_ticks': 9 + 3 * self.members.index(node) + self.seed % 3,
                         'heartbeat_ticks': 2, 'initial_voters': self.initial_voters})

    def start_all(self):
        for node in self.members:
            self.start(node)

    def stop(self, node):
        worker = self.workers.pop(node, None)
        if worker:
            worker.close()
        self.memory[node] = {}
        self.record('stop', node=node)

    def step(self, node, event, *, crash_after=None):
        assert node in self.workers
        self.record('event', node=node, event=event)
        value = self.workers[node].call(deepcopy({
            'node_id': node, 'members': self.members, 'durable': self.disk[node],
            'volatile': self.memory[node], 'event': event}))
        assert type(value) is dict and set(value) == {'volatile', 'effects'}, value
        assert type(value['volatile']) is dict and type(value['effects']) is list
        # Serialization removes aliases and ensures effects contain JSON values.
        value = json.loads(json.dumps(value))
        self.memory[node] = value['volatile']
        for index, effect in enumerate(value['effects']):
            if crash_after == index:
                self.stop(node)
                return value['effects']
            assert type(effect) is dict
            kind = effect.get('type')
            if kind == 'persist':
                assert set(effect) == {'type', 'state'} and type(effect['state']) is dict
                self.disk[node] = deepcopy(effect['state'])
            elif kind == 'send':
                assert set(effect) == {'type', 'target', 'body'}
                assert effect['target'] in self.members and type(effect['body']) is dict
                self.network.append({'source': node, 'target': effect['target'], 'body': effect['body']})
            elif kind in ('reply', 'retry'):
                fields = {'type', 'call_id', 'result'} if kind == 'reply' else {'type', 'call_id'}
                assert set(effect) == fields and effect['call_id'] in self.calls, effect
                self.replies.append(deepcopy(effect))
            else:
                raise AssertionError(f'unknown effect type: {kind}')
            self.record('effect', node=node, effect=effect)
        if crash_after is not None and crash_after == len(value['effects']):
            self.stop(node)
        return value['effects']

    def invoke(self, node, request, *, crash_after=None):
        identity = request['request_id']
        call_id = f'call-{len(self.calls) + 1}'
        now = self.record('invoke', node=node, call_id=call_id, request=request)
        if identity in self.histories:
            assert request['op'] != 'get', 'every read attempt needs a fresh request_id'
            assert self.histories[identity]['request'] == request, 'conflicting client identity'
        else:
            self.histories[identity] = {'request': deepcopy(request), 'invoke': now,
                                      'complete': None, 'result': None}
        self.calls[call_id] = identity
        if node in self.workers:
            self.step(node, {'type': 'client', 'call_id': call_id, 'request': request}, crash_after=crash_after)
        return call_id

    def deliver_reply(self, index=0, *, drop=False):
        effect = self.replies.pop(index)
        now = self.record('drop-reply' if drop else 'deliver-reply', effect=effect)
        if not drop and effect['type'] == 'reply':
            if effect['call_id'] in self.call_results:
                self.record('ignore-duplicate-call-reply', call_id=effect['call_id'])
                return effect
            self.call_results[effect['call_id']] = deepcopy(effect['result'])
            identity = self.calls[effect['call_id']]
            if identity in self.results:
                assert json.dumps(self.results[identity], sort_keys=True) == json.dumps(effect['result'], sort_keys=True), 'write retry changed its original result'
            else:
                self.results[identity] = deepcopy(effect['result'])
                self.histories[identity].update(complete=now, result=deepcopy(effect['result']))
        return effect

    def deliver(self, index=0, *, duplicate=False, drop=False, crash_after=None):
        message = self.network[index] if duplicate else self.network.pop(index)
        self.record('drop-message' if drop else 'deliver-message', message=message, duplicate=duplicate)
        target, source = message['target'], message['source']
        if not drop and target in self.workers and (source, target) not in self.blocked:
            return self.step(target, {'type': 'message', 'source': source, 'body': message['body']},
                             crash_after=crash_after)
        return []

    def round(self, *, messages=100, deliver_replies=True):
        for node in self.members:
            if node in self.workers:
                self.step(node, {'type': 'tick'})
        # A bounded fair slice prevents an implementation's retransmission loop
        # from making the scheduler itself loop forever.
        for _ in range(min(messages, len(self.network))):
            self.deliver()
        while deliver_replies and self.replies:
            self.deliver_reply()

    def close(self):
        for node in list(self.workers):
            self.stop(node)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
