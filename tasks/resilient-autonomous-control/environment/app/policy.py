"""The controller. Replace this stub with a working policy.

A new Policy object is created for every episode. `act` is called once per
step with the current observation and must return one action number (0-6).
See docs/INTERFACE.md.
"""


class Policy:
    def __init__(self):
        pass

    def act(self, observation: dict) -> int:
        # Stub: always answer "done", which does nothing.
        return 6
