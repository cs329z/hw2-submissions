"""Landing controller for the LV-1 vehicle.

This stub leaves the engine off. Replace it with your controller.
See /app/lander.py for the vehicle, the observation and the action.
"""


class Controller:
    def __init__(self):
        pass

    def act(self, obs: dict) -> dict:
        return {"throttle": 0.0, "gimbal": 0.0, "rcs": 0.0}
