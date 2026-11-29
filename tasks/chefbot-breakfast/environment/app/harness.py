"""Run a breakfast controller in the symbolic kitchen and grade the result.

The controller only ever sees the four objects passed to `run(...)`:
  robot      - RobotAPI (chefbot/interface/robot_api.py)
  detector   - Detector (chefbot/interface/detector.py)
  clock      - Clock    (chefbot/interface/clock.py)
  kitchen_map - dict: fixtures (incl. burners) and where the objects start
They are thin proxies: only the public interface methods are reachable.

Grading is ground truth: the world's relation lines at the end, against GOAL.
"""

from __future__ import annotations

import importlib.util
import math
import re
from pathlib import Path

import numpy as np

from chefbot.environments.success import check_success
from chefbot.environments.symbolic.perception import SymbolicDetector
from chefbot.environments.symbolic.robot import SymbolicClock, SymbolicRobot
from chefbot.environments.symbolic.world import Rates, World
from chefbot.interface.types import Pose2D

SIM_TIME_LIMIT_S = 90 * 60  # the breakfast must be done within 90 minutes of sim time
CALL_LIMIT = 20_000  # API calls per run (stops busy loops that never let time pass)

# The breakfast, as ground-truth relation lines (regexes): ChefBot's jobs/scrambled_eggs.yaml, plus toast and a mug.
GOAL = {
    "require": [
        r"^cracked_egg_1: on plate$", r"^cracked_egg_2: on plate$",
        r"^cracked_egg_1: beaten ", r"^cracked_egg_2: beaten ",
        r"^cracked_egg_1: scrambled ", r"^cracked_egg_2: scrambled ",
        r"^cracked_egg_1: cook state = set ", r"^cracked_egg_2: cook state = set ",
        r"^bread: on plate$", r"^bread: cook state = toasted ",
        r"^plate: on table$", r"^mug: on table$",
    ],
    "forbid": [r"^burner_\d+: on", r"^toaster: on", r"overcooked", r"burnt", r"splattered", r"has eggshell in it",
               r"^fridge: open", r"^cabinet_\d+: open"],
}  # fmt: skip

# The failure rates every run uses (per attempt): noise.yaml, with silent misplacements raised to 15%.
NOISE = {"grasp": 0.10, "place": 0.15, "nav": 0.05, "detect_miss": 0.05, "actuate": 0.10, "power": 0.05, "tool": 0.05,
         "crack_early": 0.05}  # fmt: skip


class OutOfTime(Exception):
    """Raised inside the controller once the run's sim-time or call budget is used up."""


class _Budget:
    def __init__(self, world: World):
        self.world, self.calls = world, 0

    def tick(self) -> None:
        self.calls += 1
        if self.world.t > SIM_TIME_LIMIT_S:
            raise OutOfTime(f"sim time limit of {SIM_TIME_LIMIT_S} s reached")
        if self.calls > CALL_LIMIT:
            raise OutOfTime(f"more than {CALL_LIMIT} API calls")


def _proxy(name: str, target, methods: tuple[str, ...], budget: _Budget):
    """An object exposing only `methods` of `target`, each counted against the budget."""

    def make(method):
        bound = getattr(target, method)

        def call(*args, **kwargs):
            budget.tick()
            return bound(*args, **kwargs)

        call.__name__ = method
        call.__doc__ = bound.__doc__
        return call

    return type(name, (), {"__slots__": (), **{m: staticmethod(make(m)) for m in methods}})()


ROBOT_METHODS = ("go_to_pose", "align_to_point", "wait", "get_status", "stop", "pick", "place",
                 "actuate_fixture", "set_power", "use_tool", "get_held", "get_base_pose", "capabilities")  # fmt: skip


def build(kitchen: str | Path, objects: list[dict], seed: int, noise: dict | None = None, start: dict | None = None):
    world = World.load(kitchen, objects)
    start = start or {}
    pose = Pose2D(float(start.get("x", 3.0)), float(start.get("y", 2.0)), math.radians(float(start.get("yaw_deg", -90))))
    robot = SymbolicRobot(world, pose, Rates(**(NOISE if noise is None else noise)), np.random.default_rng(seed))
    return world, robot, SymbolicDetector(robot), SymbolicClock(world)


def load_controller(path: str | Path):
    spec = importlib.util.spec_from_file_location("controller", str(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not callable(getattr(module, "run", None)):
        raise AttributeError(f"{path} defines no run(robot, detector, clock, kitchen_map)")
    return module


class Disturbances:
    """People in the kitchen: each disturbance fires once, when its condition has held for `for_s` seconds.

    Conditions (`when`):
      {line: <regex>}                      a ground-truth relation line matches (e.g. "^plate: on table$")
      {heat: <object>, at_least: <s>}      the object has had at least this many seconds of heat
    Actions (`do`): move (object, to: place), open / close (target), set_power (target, turn_on: true | false).
    """

    STEP_S = 1.0  # time is let pass in steps of at most this, so conditions are checked as it passes

    def __init__(self, world: World, specs: list[dict]):
        self.world, self.pending, self.fired = world, [dict(s) for s in specs], []
        self._since: dict[int, float] = {}
        advance = world.advance

        def stepped(dt: float) -> None:
            end = world.t + dt
            while world.t < end - 1e-9:
                advance(min(self.STEP_S, end - world.t))
                self.check()

        world.advance = stepped
        self.check()

    def _holds(self, cond: dict) -> bool:
        world = self.world
        if "line" in cond:
            return any(re.search(cond["line"], line) for line in world.describe().splitlines())
        if "heat" in cond:
            thing = world.things.get(cond["heat"])
            return thing is not None and thing.heat >= float(cond["at_least"])
        raise ValueError(f"unknown condition {cond}")

    def check(self) -> None:
        world = self.world
        for spec in list(self.pending):
            key = id(spec)
            if not self._holds(spec["when"]):
                self._since.pop(key, None)
                continue
            since = self._since.setdefault(key, world.t)
            if world.t - since + 1e-9 < float(spec.get("for_s", 0)):
                continue
            self.pending.remove(spec)
            self._apply(spec)
            self.fired.append(f"t={world.t:.0f}s: {spec.get('note') or spec['do']}")

    def _apply(self, spec: dict) -> None:
        world, op = self.world, spec["do"]
        if op == "move":
            if world.held == spec["object"]:
                return  # the robot is holding it: nobody takes it out of the gripper
            # A person puts it where there is room: the named surface, else the nearest other counter / the sink.
            target = world.fixtures[spec["to"]]
            others = sorted((f for f in world.fixtures.values() if f.kind in ("counter", "sink") and f is not target),
                            key=lambda f: float(np.linalg.norm(f.location - target.location)))  # fmt: skip
            for fixture in [target, *others]:
                if not math.isnan(world._free_slot(fixture.name, None)):
                    world.move(spec["object"], fixture.name)
                    return
            return  # nowhere to put it: they leave it be
        elif op in ("open", "close"):
            world.fixtures[spec["target"]].open = op == "open"
        elif op == "set_power":
            target = spec["target"]
            if target == "burner_under":  # the burner under the given object (its pan)
                holder = world.things[spec["object"]].where
                target = holder[1] if holder and holder[1] in world.burners else None
                if target is None:
                    return
            world.set_power(target, bool(spec["turn_on"]))
        else:
            raise ValueError(f"unknown disturbance {op!r}")


def run_episode(controller_path, kitchen, objects, seed, noise=None, start=None, map_objects=None,
                disturbances=None) -> dict:  # fmt: skip
    """`map_objects`: where the map believes the objects are (a stale map); default: where they are."""
    world, robot, detector, clock = build(kitchen, objects, seed, noise, start)
    kitchen_map = World.load(kitchen, map_objects).map_dict() if map_objects else world.map_dict()
    people = Disturbances(world, disturbances or [])
    budget = _Budget(world)
    proxies = (
        _proxy("Robot", robot, ROBOT_METHODS, budget),
        _proxy("Detector", detector, ("detect",), budget),
        _proxy("Clock", clock, ("now", "sleep"), budget),
    )
    error = None
    try:
        load_controller(controller_path).run(*proxies, kitchen_map)
        robot.wait()  # let a motion still in progress finish
    except OutOfTime as exc:
        error = f"stopped: {exc}"
    except Exception as exc:  # noqa: BLE001 - a crashing controller fails the run
        error = f"controller raised {type(exc).__name__}: {exc}"
    lines = world.describe().splitlines()
    result = check_success(GOAL, lines)
    if world.t > SIM_TIME_LIMIT_S:
        result["success"] = False
        result["forbidden_present"] = [*result["forbidden_present"], "over the sim time limit"]
    if error:
        result["success"] = False
    return {"success": bool(result["success"]), "missing": result["missing"], "broken": result["forbidden_present"],
            "error": error, "sim_time_s": round(world.t, 1), "calls": budget.calls, "disturbances": people.fired,
            "final_state": lines}  # fmt: skip
