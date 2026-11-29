# Resilient Autonomous Control Under Sensor and Actuator Uncertainty

*Developing a reliable autonomous controller when both its commands and its camera can fail*

You are engineering the control software for an autonomous robot. The robot
is simulated in MiniGrid, a controlled grid-world simulation of navigation,
position estimation, and object manipulation: rooms, doors, keys, and loose
objects. At every step the robot sees only a 7×7 patch of squares in front of
it. It is never told where it is, and it has no map.

Two parts of the robot are unreliable.

- **Drive.** Each forward command has a 10% chance of being lost. A lost
  command does nothing (the robot stays where it is) but still uses a step.
  The robot is not told when this happens. Turning, picking up, dropping and
  toggling always work.
- **Camera.** At each step after the first, there is a 5% chance that no
  picture arrives (`"image"` is `null`) and a 10% chance that the camera
  delivers the picture it took one step earlier, that is, the true view from
  before the robot's most recent action. Nothing marks a late picture as late.
  The compass (`"direction"`) and the mission text are always current.

**Your task:** implement the controller in `/app/policy.py` so that the robot
completes its mission in every one of the seven kinds of world listed in
`/app/docs/INTERFACE.md`: reaching a goal square, or picking up a named
object, which can require exploring, opening doors, fetching a key for a
locked door, and moving an object that is in the way.

## What must keep working

`/app/policy.py` must define a class `Policy` with:

```python
class Policy:
    def __init__(self): ...
    def act(self, observation: dict) -> int: ...
```

A new `Policy` is created for each episode. `act` receives the current
observation and returns one action number. The observation format, the
actions, the drive and camera faults, the rules of the worlds, and the seven
levels are described in `/app/docs/INTERFACE.md`.

The controller must decide from the observations it is given. It is not given
the environment object, the robot's position, or the random seed, and the
evaluation does not make them available. You may add other files under `/app`
and import them from `policy.py`. The Python standard library and NumPy are
sufficient.

## What you have

- `/app/policy.py` — a stub that does nothing useful.
- `/app/docs/INTERFACE.md` — observation format, actions, world rules, levels.
- `/app/run_episodes.py` — runs your policy on episodes of your choice, with
  the drive and camera faults applied, and reports which ones it solved. Any
  seed can be used for practice.
- `/app/episode_runner.py`, `/app/policy_host.py` — how episodes are run. You
  do not need to change them; the evaluation uses its own copies.
- MiniGrid 3.2.0 is installed, so you can also study the levels directly.

## How your work is evaluated

After you finish, `/app/policy.py` (with any other files in `/app`) is run on
50 episodes of each of the seven levels (350 episodes), with seeds you have
not been given, with the drive and camera faults applied. Each episode has
twice the level's standard step limit. The policy has 60 seconds in total per
episode, and all 350 episodes together must finish within 10 minutes.

A lost command or a late picture cannot always be detected at once, so a
little slack is allowed: the task counts as solved if the robot completes its mission in at
least 348 of the 350 episodes.
