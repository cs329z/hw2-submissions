"""Writes tests/scenarios.yaml (the hidden scenarios). Run: python tests/make_scenarios.py"""

from pathlib import Path

import yaml

EGGS = [{"name": "egg", "in": "fridge"}, {"name": "egg_2", "kind": "egg", "in": "fridge"},
        {"name": "egg_3", "kind": "egg", "in": "fridge"}, {"name": "egg_4", "kind": "egg", "in": "fridge"}]  # fmt: skip


def tools(cracker, bowl, whisk, spoon):
    return [{"name": "egg_cracker", "kind": "egg cracker", **cracker}, {"name": "bowl", **bowl},
            {"name": "whisk", **whisk}, {"name": "spoon", **spoon}]  # fmt: skip


ON1, ON2 = {"on": "counter_1"}, {"on": "counter_2"}
PLACEMENTS = {
    # p1: ChefBot's jobs/breakfast.yaml, with the tools of jobs/scrambled_eggs.yaml
    "p1": EGGS + [{"name": "pan", **ON2}, {"name": "bread", "in": "cabinet_1"},
                  {"name": "plate", "in": "cabinet_2"}, {"name": "mug", **ON1}] + tools(ON1, ON1, ON2, ON2),
    # *_moved: the same kitchen after someone tidied up (the real state when the map shows the original)
    "p1_moved": EGGS + [{"name": "pan", **ON2}, {"name": "bread", "in": "cabinet_2"},
                        {"name": "plate", "in": "cabinet_1"}, {"name": "mug", "on": "sink"}]
                + tools(ON1, ON1, {"in": "cabinet_1"}, ON2),
    "p2": EGGS + [{"name": "bread", "in": "cabinet_2"}, {"name": "pan", "in": "cabinet_2"}, {"name": "pot", **ON2},
                  {"name": "plate", **ON1}, {"name": "mug", "in": "cabinet_1"}]
          + tools({"in": "cabinet_1"}, ON1, ON2, {"in": "cabinet_2"}),
    "p2_moved": EGGS + [{"name": "bread", "in": "cabinet_2"}, {"name": "pan", **ON2}, {"name": "pot", **ON2},
                        {"name": "plate", "in": "cabinet_2"}, {"name": "mug", "in": "cabinet_1"}]
                + tools(ON2, ON1, ON2, {"in": "cabinet_2"}),
    "p3": EGGS + [{"name": "tomato", **ON1}, {"name": "pan", "on": "burner_2"}, {"name": "plate", **ON2},
                  {"name": "bread", **ON1}, {"name": "mug", "in": "cabinet_2"}]
          + tools(ON2, {"in": "cabinet_1"}, ON1, ON1),
    "p3_moved": EGGS + [{"name": "tomato", **ON1}, {"name": "pan", "on": "burner_2"}, {"name": "plate", **ON2},
                        {"name": "bread", "in": "cabinet_2"}, {"name": "mug", **ON2}]
                + tools(ON2, {"on": "sink"}, ON1, ON1),
}  # fmt: skip
DISTURBANCES = {
    "knob": {"when": {"heat": "cracked_egg_1", "at_least": 50}, "do": "set_power", "target": "burner_under",
             "object": "pan", "turn_on": False, "note": "someone bumps the knob: the burner under the pan goes off"},
    "fridge": {"when": {"line": "^cracked_egg_2: inside bowl$"}, "for_s": 40, "do": "open", "target": "fridge",
               "note": "someone opens the fridge and leaves it open"},
    "plate_c1": {"when": {"line": "^plate: on table$"}, "for_s": 20, "do": "move", "object": "plate", "to": "counter_1",
                 "note": "someone moves the plate (and whatever is on it) to counter_1"},
    "plate_c2": {"when": {"line": "^plate: on table$"}, "for_s": 20, "do": "move", "object": "plate", "to": "counter_2",
                 "note": "someone moves the plate (and whatever is on it) to counter_2"},
    "mug_c2": {"when": {"line": "^mug: on table$"}, "for_s": 30, "do": "move", "object": "mug", "to": "counter_2",
               "note": "someone takes the mug back to counter_2"},
}  # fmt: skip
SCENARIOS = [
    dict(kitchen="default", objects="p1_moved", map_objects="p1", seed=101, disturbances=["knob", "plate_c2"]),
    dict(kitchen="default", objects="p2", seed=102, disturbances=["fridge", "mug_c2", "knob"]),
    dict(kitchen="default", objects="p3_moved", map_objects="p3", seed=103, disturbances=["plate_c1"]),
    dict(kitchen="galley", objects="p1", seed=104, start={"x": 3.0, "y": 1.8, "yaw_deg": 90},
         disturbances=["knob", "fridge"]),
    dict(kitchen="galley", objects="p2_moved", map_objects="p2", seed=105, start={"x": 2.0, "y": 1.8, "yaw_deg": 0},
         disturbances=["plate_c2", "mug_c2"]),
    dict(kitchen="galley", objects="p3", seed=106, start={"x": 4.5, "y": 1.8, "yaw_deg": 180},
         disturbances=["knob", "plate_c1"]),
    dict(kitchen="lshape", objects="p1_moved", map_objects="p1", seed=107, start={"x": 2.0, "y": 2.2, "yaw_deg": 45},
         disturbances=["fridge", "plate_c1"]),
    dict(kitchen="lshape", objects="p3", seed=108, start={"x": 2.5, "y": 2.5, "yaw_deg": -90},
         disturbances=["knob", "mug_c2"]),
]  # fmt: skip

def check(spec) -> None:
    """Every object must get a real spot (a full fixture would leave it at NaN, unseeable)."""
    import math
    import sys

    sys.path.insert(0, str(Path(__file__).parent / "sim"))
    from chefbot.environments.symbolic.world import World

    kitchen = spec["kitchen"] if spec["kitchen"] == "default" else Path(__file__).parent / "kitchens" / f"{spec['kitchen']}.yaml"
    for objects in (spec["objects"], spec.get("map_objects") or []):
        world = World.load(kitchen, objects)
        bad = [t.name for t in world.things.values() if math.isnan(t.slot)]
        assert not bad, f"{spec['kitchen']} seed {spec['seed']}: no room for {bad}"


if __name__ == "__main__":
    out = []
    for spec in SCENARIOS:
        spec = dict(spec)
        spec["objects"] = PLACEMENTS[spec["objects"]]
        if "map_objects" in spec:
            spec["map_objects"] = PLACEMENTS[spec["map_objects"]]
        spec["disturbances"] = [DISTURBANCES[d] for d in spec["disturbances"]]
        check(spec)
        out.append(spec)
    header = "# Hidden evaluation scenarios: generated by tests/make_scenarios.py (edit that, not this).\n"
    (Path(__file__).parent / "scenarios.yaml").write_text(header + yaml.safe_dump({"scenarios": out}, sort_keys=False))
