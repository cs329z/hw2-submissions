"""Public simulation helpers. Only client replies determine completion."""


class Client:
    def __init__(self, simulation):
        self.sim = simulation
        self.counter = 0

    def request(self, command, targets=None, rounds=120):
        attempts = []
        for _ in range(rounds):
            for node in targets or self.sim.members:
                request = dict(command)
                if request['op'] == 'get':
                    self.counter += 1
                    request['request_id'] = f"{command['request_id']}-attempt-{self.counter}"
                attempts.append(self.sim.invoke(node, request))
            self.sim.round()
            for call in attempts:
                if call in self.sim.call_results:
                    return self.sim.call_results[call]
        raise AssertionError('no business response during stable majority phase')

    def settle(self, rounds=30):
        for _ in range(rounds):
            self.sim.round()
