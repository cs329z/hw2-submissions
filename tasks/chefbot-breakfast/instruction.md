# Write a breakfast controller for a kitchen robot

You are writing the control program for ChefBot, a mobile manipulator that cooks in a
home kitchen. The kitchen is simulated (symbolically: no physics, but realistic
timing and realistic failures). Write `/app/controller.py` so that the robot makes
breakfast on its own, in kitchens it has not seen before.

## What to write

`/app/controller.py` must define

```python
def run(robot, detector, clock, kitchen_map) -> None:
    ...
```

The run ends when `run` returns (a motion still in progress is allowed to finish).

- `robot` is a `RobotAPI` (`/app/chefbot/interface/robot_api.py`). Every motion
  (`align_to_point`, `go_to_pose`, `pick`, `place`, `actuate_fixture`, `set_power`,
  `use_tool`) is non-blocking: start it, then call `robot.wait()`, which lets the time pass and returns
  a `MotionResult` whose `status` tells you whether it worked
  (`/app/chefbot/interface/types.py`, `MotionStatus`). The arm only reaches what is in
  front of the base, so drive to a thing (`align_to_point`) before working on it.
- `detector.detect([labels])` returns `Detection`s of what the robot's camera sees from
  where it stands (world positions; doors and handles carry an `open`/`closed` state,
  burners and appliances `on`/`off`). Things inside a closed fridge or cabinet cannot be
  seen. `pick`, `place`, `actuate_fixture` and `set_power` take a `Detection`, as does the
  target of `use_tool` (`lower_into`, `pour`; `squeeze`, `release`, `lift_out` and `stir`
  work the held tool and take none, `stir` takes `seconds`).
- `clock.now()` is the run time in seconds; `clock.sleep(s)` lets time pass.
- `kitchen_map` is a dict: `fixtures` (every fixture and burner by name, with its
  `location` and `facing`) and `objects` (each object's starting `location` and the
  fixture it starts `in`/on). Labels are names without the numeric suffix
  (`cabinet_2` -> `cabinet`, `burner_3` -> `burner`); openable fixtures are detected through
  their handle, e.g. `"fridge handle"`.

You may import the standard library, `numpy` and `chefbot.interface` (e.g. `Pose2D`,
`MotionStatus`). Use only the four objects passed to `run`: do not reach into the
simulator (no private attributes, `gc`, `inspect`, frame or closure tricks, `sys.modules`,
importing `chefbot.environments.symbolic` or `harness`). Controllers that do are
given reward 0.

The simulator's source is in `/app/chefbot/environments/symbolic/` if you want to read
exactly how it behaves (timings are in `timing.yaml`).

## The breakfast

Scrambled eggs and toast (ChefBot's `scrambled_eggs` job, plus toast and a mug). When `run`
returns, the kitchen must be in this state:

- **two eggs** have been cracked into the **bowl** with the **egg cracker**, **beaten** with
  the **whisk**, poured into the **pan** and **scrambled** there with the **spoon** while
  cooking, until they are **set** (not raw, still cooking, or overcooked), and both are **on
  the plate** (in ground truth: `cracked_egg_1` and `cracked_egg_2`, the first two eggs
  cracked);
- no food has **eggshell** in it and nothing is **splattered**;
- the **bread** has been toasted in the **toaster** (cook state `toasted`, not burnt) and is
  **on the plate**;
- the **plate** is **on the table**, and the **mug** is **on the table**;
- **every burner is off**, the **toaster is off**, the **fridge and every cabinet are closed**;
- nothing is overcooked or burnt.

How the tools work (ChefBot's job hints; the simulator source has every detail):

- **Cracking**: the egg cracker takes one egg at a time. `place` an egg onto the egg cracker,
  `pick` up the cracker, `use_tool("lower_into", bowl)` to hold it over the bowl, then
  `use_tool("squeeze")` cracks the egg into the bowl (`use_tool("release")` lets go of the
  handles). The shell stays in the cracker: empty it into the **trash can**
  (`use_tool("pour", trash_can)`) before the next egg, or the next egg will not go in.
  Squeezed while not over anything, the egg spills. 5% of the time an egg **cracks too early**
  as it goes into the cracker and is lost: the `place` ends with status `failed`. There are
  **four eggs** in the fridge.
- **Beating**: lower the whisk into the bowl and `squeeze` to run it; the eggs are beaten after
  30 s of running whisk. **`release` it before you lift it out** (`lift_out`, or any driving,
  which lifts a lowered tool out by itself): a whisk lifted out while running splatters the
  bowl.
- **Pouring**: holding a container (the bowl, the pan, the cracker), `use_tool("pour", target)`
  moves what is in it into / onto the target.
- **Scrambling**: holding the spoon lowered into the pan, `use_tool("stir", seconds=s)` stirs
  for `s` seconds. Eggs are scrambled once they have been stirred for 60 s **while cooking**
  (stirring a cold pan does not count).
- Surfaces have room for a limited number of things (a spot about every 25 cm of a counter's
  width, three spots in a cabinet); a `place` onto a full one ends with status `no_placement`.
- Cooking facts: cracked eggs in a pan on a burner that is on are set after 2 minutes of
  heat and overcooked after 5. One toaster cycle (150 s) toasts bread; the toaster turns
  itself off when the cycle ends. Food only cooks in a pan on a burner that is on (or in a
  running toaster). A burner left on with nothing on it is turned off by the robot's safety
  system after 30 s.

## What will vary

Your controller is graded on **8 hidden scenarios**. Across them:

- **The kitchen layout differs**: where the fixtures stand, which way they face, how many
  burners the stove has and how they are numbered. The fixtures are always from the same
  set (fridge, stove with burners, toaster, table, counters, cabinets, sink, ...), with
  exactly one fridge, stove, toaster, table and trash can. Read the layout from `kitchen_map`.
- **Where the objects start differs**: e.g. the pan may be on a counter, inside a cabinet
  or already on a burner; the plate, bread, mug, bowl and tools may be on a counter, in a
  cabinet or by the sink. The eggs (four) are always in the fridge. There is
  always exactly one bread, pan, plate, mug, bowl, egg cracker, whisk and spoon, and one
  trash can; other objects (a pot, milk, a tomato, ...) may be present and should be left
  alone.
- **The robot's starting pose differs.**
- **The map can be out of date.** `kitchen_map["objects"]` is where things were when the map
  was made; in some scenarios one or two of the objects have since been put somewhere else
  (another counter, the sink, another cabinet, the fridge). Look for an object where the map
  says first, and search the kitchen if it is not there.
- **People share the kitchen.** In each scenario one to three of these happen, each once,
  triggered by the state of the kitchen (not at a fixed time):
  - someone bumps the knob of the burner under the pan **off** while the eggs are cooking;
  - someone **moves the plate**, with whatever is on it, from the table to a counter (or, if
    that is full, the nearest counter or sink with room) some time after it was put on the table;
  - someone **takes the mug** from the table back to a counter (same rule);
  - someone **opens the fridge and leaves it open**, some time after the eggs came out of it.

  The detector does not report how cooked food is, so keep track of how long the eggs have
  actually had heat yourself.
- **The robot is unreliable, as real ones are.** On each attempt: a grasp fails 10% of the
  time, opening or closing a door slips 10%, a burner/toaster knob does not take 5%,
  driving with `go_to_pose` is blocked 5%, a visible object is missed by a detection 5%, a
  tool action (`lower_into`, `squeeze`, `pour`, `stir`) slips 5% (status `failed`: try again),
  and an egg cracks too early 5% (above).
  And 15% of the time a `place` onto an object (a pan, a plate) or a burner **reports
  success but the object lands beside its target**, on the fixture underneath: only looking
  again tells you.

Each scenario is limited to **90 minutes of simulated time**, 20,000 API calls and 120 s of
real time. The reward is **1 only if all 8 scenarios end in the breakfast state above**, and
0 otherwise.

## Testing

`/app/run_job.py` runs your controller in a practice scenario (the default kitchen in
`/app/chefbot/environments/symbolic/kitchens/default.yaml`; the objects, a stale map entry and
one disturbance as in `/app/breakfast.yaml`, whose comments explain the format) and prints the
final state, the disturbances that happened and whether it passed:

```bash
cd /app && python run_job.py --seed 0           # same failure rates as grading
python run_job.py --seed 3 --noise off           # no random failures
python run_job.py --kitchen my_kitchen.yaml --objects my_scenario.yaml --seed 1
```

Passing the practice scenario does not mean the hidden ones pass: test other layouts,
placements, stale maps, disturbances and seeds. Edits to the files under `/app/chefbot/` or to `/app/harness.py`
do not affect grading, which uses its own copies.
