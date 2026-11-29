#!/bin/bash
# Oracle: install the reference controller.
set -euo pipefail
cat > /app/controller.py <<'PYEOF'
"""Reference breakfast controller (the oracle).

Map-driven (no hard-coded coordinates) and closed-loop:
- every motion is waited on and its status checked; failed attempts are retried;
- every placement is confirmed by looking (a place can report success while the object
  landed beside its target);
- the map is only a first guess: an object not found where the map says is searched for
  (surfaces first, then inside the fridge and cabinets);
- scrambled eggs the way ChefBot's jobs/scrambled_eggs.yaml describes: crack two eggs into the
  bowl with the egg cracker (emptying the shell into the trash after each, and taking another
  egg when one cracks too early), beat them with the whisk (released before it is lifted out),
  pour them into the pan, and stir them on the heat;
- while the eggs cook the robot stirs in short turns, watches the burner between turns,
  relights it if it went off, and counts the seconds of heat itself (cook state is not observable);
- at the end it checks the whole goal state and repairs whatever people changed, until
  everything holds.
"""

import numpy as np

EGGS_HEAT_S = 190.0  # cracked eggs: set after 120 s of heat, overcooked after 300 s: aim inside the window
STIR_S = 15.0  # stir in short turns, checking the burner between them
WHISK_S = 36.0  # beaten after 30 s of whisking
TRIES = 25
OPENABLE = ("fridge", "cabinet")


class Failed(Exception):
    pass


def run(robot, detector, clock, kitchen_map):
    fixtures = kitchen_map["fixtures"]
    objects = kitchen_map["objects"]

    def label(name):
        head, _, tail = name.rpartition("_")
        return (head if tail.isdigit() else name).replace("_", " ")

    def xyz(name, z=0.9):
        x, y = fixtures[name]["location"]
        return np.array([x, y, z])

    def finish():
        return robot.wait()

    last = {"point": None, "pose": None}

    def go_to(point):
        point = np.asarray(point, dtype=float)
        pose = robot.get_base_pose()
        if last["point"] is not None and np.allclose(last["point"], point) and last["pose"] == pose:
            return  # already standing there
        for _ in range(TRIES):
            robot.align_to_point(point)
            if finish().status == "success":
                last["point"], last["pose"] = point, robot.get_base_pose()
                return
        raise Failed(f"could not reach {point}")

    def see(kind, near=None, radius=0.5):
        """Detections of `kind`, nearest `near` first, within `radius` of it; retries missed detections."""
        for _ in range(4):
            found = detector.detect([kind])
            if near is not None:
                near_xy = np.asarray(near, dtype=float)[:2]
                found = [d for d in found if np.linalg.norm(d.position_world[:2] - near_xy) <= radius]
                found.sort(key=lambda d: np.linalg.norm(d.position_world[:2] - near_xy))
            if found:
                return found
        return []

    def door_state(fixture):
        go_to(xyz(fixture))
        handles = see(f"{label(fixture)} handle", xyz(fixture), 1.0)
        return handles[0] if handles else None

    def set_door(fixture, want_open):
        for _ in range(TRIES):
            handle = door_state(fixture)
            if handle is None:
                continue
            if handle.state == ("open" if want_open else "closed"):
                return
            robot.actuate_fixture(handle, want_open)
            finish()
        raise Failed(f"could not {'open' if want_open else 'close'} {fixture}")

    def power_state(kind, point, radius):
        go_to(point)
        found = see(kind, point, radius)
        return found[0] if found else None

    def set_power(kind, point, on, radius=0.3):
        for _ in range(TRIES):
            found = power_state(kind, point, radius)
            if found is None:
                continue
            if found.state == ("on" if on else "off"):
                return
            robot.set_power(found, on)
            finish()
        raise Failed(f"could not turn {kind} {'on' if on else 'off'}")

    # What the robot believes: object -> (fixture it is in / on, xy). Starts from the (possibly stale) map.
    where = {name: (spec["in"], np.array(spec["location"], dtype=float)) for name, spec in objects.items()}
    surfaces = [n for n in fixtures if label(n) in ("counter", "table", "sink", "stove")]
    containers = [n for n in fixtures if label(n) in OPENABLE]

    WANTED = ("egg", "bread", "pan", "plate", "mug", "bowl", "egg cracker", "whisk", "spoon")

    def look_at(fixture, kind):
        """Look for `kind` at a fixture (or inside it, if open); remember every wanted object seen there."""
        seen = {}
        for _ in range(3):
            for det in detector.detect(list(WANTED)):
                if np.linalg.norm(det.position_world[:2] - xyz(fixture)[:2]) <= 1.0 and det.label not in seen:
                    seen[det.label] = det
            if kind in seen:
                break
        held = robot.get_held()
        for name, det in seen.items():
            if held is None or held.label != name:
                where[name] = (fixture, det.position_world[:2])
        return seen.get(kind)

    def locate(obj):
        """Find `obj` (believed location first, then everywhere) and remember where it is. Leaves the
        container it is in open if it is inside one; returns that container (or None)."""
        kind = label(obj)
        believed, xy = where.get(obj, (None, None))
        order = ([believed] if believed in fixtures else []) + [f for f in surfaces + containers if f != believed]
        for fixture in order:
            inside = label(fixture) in OPENABLE
            if inside:
                set_door(fixture, True)
            else:
                go_to(xyz(fixture))
            det = look_at(fixture, kind)
            if det is not None:
                where[obj] = (fixture, det.position_world[:2])
                return fixture if inside else None
            if inside:
                set_door(fixture, False)
        raise Failed(f"cannot find the {kind} anywhere")

    def pick(obj):
        kind = label(obj)
        for _ in range(TRIES):
            if robot.get_held() is not None:
                return
            xy = where[obj][1]
            go_to(np.array([*xy, 0.9]))
            found = see(kind, xy, 0.6)
            if not found:
                locate(obj)
                continue
            robot.pick(found[0])
            result = finish()
            if result.status == "success" and robot.get_held() is not None:
                return
        raise Failed(f"could not pick up {obj}")

    def fetch(obj):
        """Find and pick up `obj`, opening (and afterwards closing) a fridge / cabinet it is inside."""
        holder = where[obj][0]
        door = holder if holder in fixtures and label(holder) in OPENABLE else None
        if door:
            set_door(door, True)
        go_to(np.array([*where[obj][1], 0.9]))
        if not see(label(obj), where[obj][1], 0.6):
            if door:
                set_door(door, False)
            door = locate(obj)
        pick(obj)
        if door:
            set_door(door, False)

    def place(obj, target_kind, target_point, target_radius=0.3, holder=None, tries=TRIES):
        """Put the held `obj` on / in the `target_kind` near `target_point`; confirm it landed there."""
        kind = label(obj)
        for _ in range(tries):
            if robot.get_held() is None:
                pick(obj)
            go_to(target_point)
            targets = see(target_kind, target_point, target_radius)
            if not targets:
                continue
            target = targets[0]
            robot.place(target)
            if finish().status != "success":
                continue
            spot = target.position_world
            landed = see(kind, spot, 0.6)
            if landed and (np.linalg.norm(landed[0].position_world[:2] - spot[:2]) < 0.05
                           or target_kind in ("table", "toaster", "counter")):  # fmt: skip
                where[obj] = (holder or target_kind, landed[0].position_world[:2])
                return target
            if landed:  # it landed beside the target: pick it up again
                where[obj] = (None, landed[0].position_world[:2])
                pick(obj)
        raise Failed(f"could not place {obj} on the {target_kind}")

    def first(kind):
        return next(n for n in fixtures if label(n) == kind)

    burners = [n for n in fixtures if label(n) == "burner"]
    table, toaster = first("table"), first("toaster")
    table_pt, toaster_pt = xyz(table), xyz(toaster)

    def plate_on_table():
        """The plate's detection if it is on the table (looked at from the table), else None."""
        go_to(table_pt)
        found = see("plate", table_pt, 1.0)
        if found:
            where["plate"] = (table, found[0].position_world[:2])
            return found[0]
        return None

    def ensure_on_table(obj):
        go_to(table_pt)
        found = see(label(obj), table_pt, 1.0)
        if found:
            where[obj] = (table, found[0].position_world[:2])
            return
        fetch(obj)
        place(obj, "table", table_pt, 1.0, holder=table)

    def on_plate(obj):
        plate = plate_on_table()
        if plate is None:
            return False
        found = see(label(obj), plate.position_world, 0.3)
        return bool(found) and np.linalg.norm(found[0].position_world[:2] - plate.position_world[:2]) < 0.05

    def serve(obj):
        """`obj` onto the plate, which must be on the table."""
        for _ in range(TRIES):
            if on_plate(obj):
                return
            if plate_on_table() is None:
                if robot.get_held() is not None:  # put down what we hold first: we need the gripper
                    raise Failed("holding something while the plate is missing")
                ensure_on_table("plate")
                continue
            if robot.get_held() is None:
                fetch(obj)
            plate = plate_on_table()
            if plate is None:
                continue
            place(obj, "plate", plate.position_world, 0.3, holder="plate")
        raise Failed(f"could not serve the {obj}")

    def tool(action, target=None, seconds=None, tries=TRIES):
        """use_tool, retried while it slips; returns the final MotionResult."""
        result = None
        for _ in range(tries):
            robot.use_tool(action, target, seconds)
            result = finish()
            if result.status != "failed":
                return result
        return result

    counters = [n for n in fixtures if label(n) == "counter"]

    def put_down(obj):
        """Set the held `obj` down on the nearest counter with room (else the table)."""
        here = robot.get_base_pose()
        spots = sorted(counters, key=lambda c: np.hypot(*(np.array(fixtures[c]["location"]) - [here.x, here.y])))
        for spot in spots + [table]:
            try:
                place(obj, label(spot), xyz(spot), 1.0, holder=spot, tries=4)
                return
            except Failed:
                continue  # full (or out of luck): the next one
        raise Failed(f"nowhere to put the {obj} down")

    def target_det(kind, point, radius=0.6):
        go_to(point)
        found = see(kind, point, radius)
        return found[0] if found else None

    # 1. The pan onto a burner.
    go_to(np.array([*where["pan"][1], 0.9]))
    pan_holder, pan_start = where["pan"]
    pan_seen = see("pan", pan_start, 0.6) if label(pan_holder) == "stove" else []
    if pan_seen:
        burner = min(burners, key=lambda b: np.linalg.norm(np.array(fixtures[b]["location"]) - pan_start))
    else:
        burner = burners[0]
        fetch("pan")
        place("pan", "burner", xyz(burner, 0.92), 0.05, holder=burner)
    burner_pt = xyz(burner, 0.92)

    # 2. Toast: bread into the toaster, toaster on (it pops itself off after its cycle).
    fetch("bread")
    place("bread", "toaster", toaster_pt, 0.3, holder=toaster)
    set_power("toaster", toaster_pt, True)

    # 3. Plate and mug onto the table.
    ensure_on_table("plate")
    ensure_on_table("mug")

    # 4. Crack two eggs into the bowl.
    for obj in ("bowl", "egg_cracker"):  # find them (the map may be stale); leave them where they are
        go_to(np.array([*where[obj][1], 0.9]))
        if not see(label(obj), where[obj][1], 0.6):
            door = locate(obj)
            if door:  # inside something: take it out to a counter
                pick(obj)
                set_door(door, False)
                put_down(obj)
    trash = first("trash can")
    trash_pt = xyz(trash, 0.7)
    egg_names = [n for n in where if label(n) == "egg"]
    cracked = 0
    for _ in range(8):
        if cracked >= 2:
            break
        # an egg from wherever eggs are (the fridge, unless the map is stale)
        egg = egg_names[0]
        fetch(egg)
        cracker = target_det("egg cracker", np.array([*where["egg_cracker"][1], 0.9]))
        if cracker is None:
            locate("egg_cracker")
            put_down(egg)
            continue
        place(egg, "egg cracker", cracker.position_world, 0.3, holder="egg_cracker")
        if not see("egg", cracker.position_world, 0.1):  # it cracked too early and is gone
            continue
        pick("egg_cracker")
        bowl = target_det("bowl", np.array([*where["bowl"][1], 0.9]))
        if bowl is None or tool("lower_into", bowl).status != "success":
            put_down("egg_cracker")
            continue
        result = tool("squeeze")
        tool("release")
        tool("lift_out")
        if "cracked" in result.message and "spilled" not in result.message:
            cracked += 1
        trash_det = target_det("trash can", trash_pt, 0.6)
        tool("pour", trash_det)  # the shell into the trash
        put_down("egg_cracker")
    if cracked < 2:
        raise Failed("could not crack two eggs")

    # 5. Beat them: whisk in, run it, stop it, then lift it out (a running whisk splatters).
    fetch("whisk")
    bowl = target_det("bowl", np.array([*where["bowl"][1], 0.9]))
    tool("lower_into", bowl)
    tool("squeeze")
    clock.sleep(WHISK_S)
    tool("release")
    tool("lift_out")
    put_down("whisk")

    # 6. Into the pan, then stir on the heat, watching the burner and counting the heat.
    fetch("bowl")
    pan = target_det("pan", burner_pt, 0.3)
    tool("pour", pan)
    put_down("bowl")
    fetch("spoon")
    set_power("burner", burner_pt, True, 0.05)
    heat, t_prev, was_on = 0.0, clock.now(), True
    lowered = False
    while heat < EGGS_HEAT_S:
        if not lowered:
            pan = target_det("pan", burner_pt, 0.3)
            lowered = tool("lower_into", pan).status == "success"
        result = tool("stir", seconds=min(STIR_S, EGGS_HEAT_S - heat))
        if result.status != "success":
            lowered = False
        state = see("burner", burner_pt, 0.05)
        now = clock.now()
        is_on = bool(state) and state[0].state == "on"
        if was_on and is_on:
            heat += now - t_prev
        elif was_on or is_on:
            heat += (now - t_prev) / 2  # it changed in between: count half
        t_prev, was_on = now, is_on
        if not is_on and heat < EGGS_HEAT_S:
            set_power("burner", burner_pt, True, 0.05)
            t_prev, was_on = clock.now(), True
    set_power("burner", burner_pt, False, 0.05)
    tool("lift_out")
    put_down("spoon")

    # 7. Serve: the eggs poured onto the plate on the table, then the toast.
    def eggs_on_plate():
        plate = plate_on_table()
        if plate is None:
            return False
        found = [d for d in see("cracked egg", plate.position_world, 0.3)
                 if np.linalg.norm(d.position_world[:2] - plate.position_world[:2]) < 0.05]  # fmt: skip
        return len(found) >= 2

    for _ in range(TRIES):
        if eggs_on_plate():
            break
        if robot.get_held() is None:
            pan = target_det("pan", burner_pt, 0.3)
            robot.pick(pan)
            if finish().status != "success":
                continue
        plate = plate_on_table()
        if plate is None:  # someone took it: set the pan down on the stove, bring the plate back
            place("pan", "burner", burner_pt, 0.05, holder=burner)
            ensure_on_table("plate")
            continue
        tool("pour", plate)
    if robot.get_held() is not None:
        place("pan", "burner", burner_pt, 0.05, holder=burner)
    set_power("toaster", toaster_pt, False)  # it has popped by now (its cycle is shorter than all that)
    serve("bread")

    # 8. Check everything; repair what people changed.
    for _ in range(5):
        changed = False
        if plate_on_table() is None:
            ensure_on_table("plate")
            changed = True
        if not on_plate("bread"):
            serve("bread")
            changed = True
        go_to(table_pt)
        if not see("mug", table_pt, 1.0):
            ensure_on_table("mug")
            changed = True
        for fixture in containers:
            handle = door_state(fixture)
            if handle is not None and handle.state == "open":
                set_door(fixture, False)
                changed = True
        for b in burners:
            state = power_state("burner", xyz(b, 0.92), 0.05)
            if state is not None and state.state == "on":
                set_power("burner", xyz(b, 0.92), False, 0.05)
                changed = True
        state = power_state("toaster", toaster_pt, 0.3)
        if state is not None and state.state == "on":
            set_power("toaster", toaster_pt, False)
            changed = True
        if not changed:
            return
PYEOF
