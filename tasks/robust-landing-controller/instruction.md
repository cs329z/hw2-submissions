# Land the LV-1 test vehicle

LV-1 is a small vertical-landing rocket. You are its guidance and control engineer.
Write the flight controller that lands it on the pad, in any conditions inside its operating envelope.

## What you have

- `/app/lander.py` is the flight simulator and the plant model. It defines the physics, the vehicle constants, the sensor noise, the touchdown limits and the operating envelope (`ENVELOPE`). Read it.
- `/app/controller.py` is a stub that leaves the engine off. Replace it with your controller.
- `/app/evaluate.py` flies a controller and reports each flight:
  - `python3 evaluate.py` flies the five examples in `/app/scenarios/examples.json`.
  - `python3 evaluate.py --random 500 --seed 1` flies 500 scenarios drawn uniformly from the envelope.
  - `python3 evaluate.py --scenarios my.json` flies your own list, in the same format as the examples.
  - `python3 evaluate.py --trace 3` prints a time series of flight number 3.
- Python 3.12 and numpy are installed.

## Controller interface

`/app/controller.py` must define a class `Controller`. Each flight creates a new instance with `Controller()`.
Every 0.05 s, the simulator calls `act(obs)` and applies the returned action.

`obs` is a dict:

| Key | Meaning |
|---|---|
| `t` | time since the start of the flight (s) |
| `x`, `y` | horizontal distance from the pad centre, and height of the legs above the pad (m) |
| `vx`, `vy` | velocity (m/s) |
| `theta`, `omega` | tilt from vertical and tilt rate (rad, rad/s); positive leans toward +x |
| `fuel` | propellant left (kg) |
| `throttle`, `gimbal` | actual thrust fraction and actual gimbal angle (rad) |
| `engine_on`, `starts_left` | whether the engine is running, and how many engine starts are left (1 or 0) |

`x`, `y`, `vx`, `vy`, `theta` and `omega` include Gaussian sensor noise.

`act` returns a dict with `throttle`, `gimbal` (rad) and `rcs`.
`lander.sanitize` shows exactly how each value is applied.
The engine cannot run below 50% throttle, and it can be started only once per flight.
A throttle of 0 shuts it down, and it cannot be restarted.

## Requirements

A flight lands safely if, when the legs reach `y = 0`:

- `|x| <= 5 m`, `|vx| <= 1 m/s` and `|vy| <= 2 m/s`;
- the tilt is at most 5 degrees and the tilt rate at most 10 degrees/s.

Before touchdown, the vehicle must not tilt past 60 degrees or leave the flight area. It must touch down within 150 s.
Propellant is limited. When it runs out, the engine stops.

The controller does not know the conditions of a flight.
Each one can be **any combination** of values inside `ENVELOPE`. This covers the initial position, velocity and attitude, the propellant load, the actual dry mass and maximum thrust, the drag area, the steady wind and the gusts.

## How it is graded

Your controller flies 1,224 hidden scenarios from the envelope, using the same simulator.

- 1,024 are the corners of the envelope. Each of these ten parameters sits at the minimum or the maximum of its range, in every combination: `x0`, `y0`, `vx0`, `vy0`, `fuel0`, `dry_mass_factor`, `thrust_factor`, `drag_area`, `wind` and `gust`. The initial tilt, the tilt rate and the noise seed are drawn at random.
- 200 are drawn uniformly at random.

The task passes only if **every** flight lands safely.

You have 60 minutes. Only `/app/controller.py` is graded, as it is when you stop or when the time runs out. Save working versions there as you go.

During grading, each flight runs your controller in a separate process, as an unprivileged user. It can import modules from `/app` and numpy, but it cannot write files.
Each call to `act` must return in under 2 ms on average.
