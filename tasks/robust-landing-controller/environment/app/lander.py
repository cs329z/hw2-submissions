"""Planar (2-D) flight simulator for the LV-1 vertical-landing test vehicle.

Coordinates
-----------
x      horizontal distance from the pad centre (m), positive to the right
y      height of the landing legs above the pad (m), positive up
theta  tilt of the vehicle's long axis from vertical (rad); positive leans
       the nose toward +x
omega  d(theta)/dt (rad/s)

The controller is called every DT seconds with a noisy observation and
returns a command. The physics runs SUBSTEPS smaller steps per call.
"""

from __future__ import annotations

import math
import random
from dataclasses import asdict, dataclass, fields

# ---------------------------------------------------------------- simulation
DT = 0.05  # control period (s): the controller runs at 20 Hz
SUBSTEPS = 5  # physics steps per control period
TIME_LIMIT = 150.0  # s; a flight that has not touched down by then fails
G = 9.81  # gravity (m/s^2)
G0 = 9.80665  # standard gravity used in the rocket equation
RHO = 1.225  # air density (kg/m^3)

# ------------------------------------------------- vehicle (nominal values)
# The actual dry mass, maximum thrust and drag area of each flight differ
# from these nominal values within ENVELOPE. The controller is not told the
# actual values.
DRY_MASS = 1000.0  # kg, without propellant
MAX_THRUST = 24000.0  # N at throttle 1.0
ISP = 290.0  # s; propellant flow = thrust / (ISP * G0)
MIN_THROTTLE = 0.5  # the engine cannot run below 50 % throttle
MAX_STARTS = 1  # the engine can be started only once per flight
SPOOL_TIME = 0.3  # s; thrust follows the throttle command with this time constant
GIMBAL_LIMIT = math.radians(6.0)  # rad
GIMBAL_RATE = math.radians(20.0)  # rad/s
ENGINE_ARM = 2.0  # m from the centre of mass to the engine gimbal
RCS_TORQUE = 600.0  # N*m at rcs = +/-1 (works with the engine on or off)
GYRATION_RADIUS = 1.6  # m; moment of inertia = total mass * GYRATION_RADIUS**2
DRAG_AREA = 2.5  # m^2, nominal drag coefficient times reference area

# ------------------------------------------------------- touchdown limits
PAD_HALF_WIDTH = 5.0  # |x| at touchdown (m)
MAX_TOUCHDOWN_VY = 2.0  # |vy| at touchdown (m/s)
MAX_TOUCHDOWN_VX = 1.0  # |vx| at touchdown (m/s)
MAX_TOUCHDOWN_TILT = math.radians(5.0)  # |theta| at touchdown (rad)
MAX_TOUCHDOWN_RATE = math.radians(10.0)  # |omega| at touchdown (rad/s)
MAX_TILT = math.radians(60.0)  # |theta| beyond this at any time: vehicle lost

# ------------------------------------------- sensor noise (1 sigma, Gaussian)
NOISE = {
    "x": 0.3,
    "y": 0.3,
    "vx": 0.05,
    "vy": 0.05,
    "theta": math.radians(0.1),
    "omega": math.radians(0.2),
}

# --------------------------------------------- operating envelope (min, max)
# Every flight's conditions lie inside these ranges. Any combination of
# values is possible.
ENVELOPE = {
    "x0": (-50.0, 50.0),  # m
    "y0": (500.0, 1000.0),  # m
    "vx0": (-5.0, 5.0),  # m/s
    "vy0": (-45.0, -15.0),  # m/s
    "theta0": (math.radians(-5.0), math.radians(5.0)),  # rad
    "omega0": (math.radians(-3.0), math.radians(3.0)),  # rad/s
    "fuel0": (250.0, 350.0),  # kg of propellant at the start
    "dry_mass_factor": (0.92, 1.08),  # actual dry mass = factor * DRY_MASS
    "thrust_factor": (0.93, 1.05),  # actual max thrust = factor * MAX_THRUST
    "drag_area": (2.0, 3.0),  # m^2
    "wind": (-8.0, 8.0),  # steady horizontal wind (m/s), positive toward +x
    "gust": (0.0, 3.0),  # gust amplitude (m/s); |gust(t)| <= this
}


@dataclass(frozen=True)
class Scenario:
    """Initial state, vehicle and weather for one flight."""

    x0: float
    y0: float
    vx0: float
    vy0: float
    theta0: float
    omega0: float
    fuel0: float
    dry_mass_factor: float
    thrust_factor: float
    drag_area: float
    wind: float
    gust: float
    seed: int  # sets the gust pattern and the sensor noise

    @classmethod
    def from_dict(cls, d: dict) -> "Scenario":
        return cls(**{f.name: (int(d[f.name]) if f.name == "seed" else float(d[f.name])) for f in fields(cls)})

    def to_dict(self) -> dict:
        return asdict(self)


def sample_scenario(rng: random.Random) -> Scenario:
    """Draw each parameter uniformly from ENVELOPE."""
    values = {name: rng.uniform(lo, hi) for name, (lo, hi) in ENVELOPE.items()}
    return Scenario(**values, seed=rng.randrange(2**31))


@dataclass
class FlightResult:
    outcome: str  # "landed", "crashed", "lost", "timeout" or "error"
    reason: str  # why the flight failed ("" if it landed)
    time: float
    x: float
    y: float
    vx: float
    vy: float
    theta: float
    omega: float
    fuel_left: float

    @property
    def landed(self) -> bool:
        return self.outcome == "landed"


class Gust:
    """Sum of three sinusoids with random frequency and phase, |gust| <= amplitude."""

    def __init__(self, amplitude: float, rng: random.Random):
        weights = [rng.uniform(0.2, 1.0) for _ in range(3)]
        total = sum(weights)
        self.terms = [
            (amplitude * w / total, 2 * math.pi * rng.uniform(0.05, 0.5), rng.uniform(0, 2 * math.pi))
            for w in weights
        ]

    def __call__(self, t: float) -> float:
        return sum(a * math.sin(w * t + p) for a, w, p in self.terms)


def _number(value, default: float = 0.0) -> float:
    try:
        v = float(value)
    except (TypeError, ValueError):
        return default
    return v if math.isfinite(v) else default


def sanitize(action) -> tuple[float, float, float]:
    """Turn a controller action into (throttle, gimbal, rcs) actuator commands.

    throttle <= 0 shuts the engine down; 0 < throttle < MIN_THROTTLE runs it at
    MIN_THROTTLE; throttle > 1 is treated as 1. gimbal is clipped to
    +/-GIMBAL_LIMIT and rcs to [-1, 1]. Missing or non-numeric values are 0.

    A positive throttle while the engine is off starts it, if a start is left
    (MAX_STARTS per flight) and there is propellant. Otherwise the engine
    stays off.
    """
    if not isinstance(action, dict):
        action = {}
    throttle = _number(action.get("throttle"))
    if throttle <= 0.0:
        throttle = 0.0
    else:
        throttle = min(max(throttle, MIN_THROTTLE), 1.0)
    gimbal = min(max(_number(action.get("gimbal")), -GIMBAL_LIMIT), GIMBAL_LIMIT)
    rcs = min(max(_number(action.get("rcs")), -1.0), 1.0)
    return throttle, gimbal, rcs


class Flight:
    """One flight. Call observe(), then step(action), until done."""

    def __init__(self, scenario: Scenario):
        s = scenario
        self.sc = s
        rng = random.Random(s.seed)
        self.gust = Gust(s.gust, rng)
        self.noise_rng = random.Random(rng.randrange(2**31))
        self.dry_mass = DRY_MASS * s.dry_mass_factor
        self.max_thrust = MAX_THRUST * s.thrust_factor
        self.t = 0.0
        self.x, self.y, self.vx, self.vy = s.x0, s.y0, s.vx0, s.vy0
        self.theta, self.omega = s.theta0, s.omega0
        self.fuel = s.fuel0
        self.engine_on = False
        self.starts = 0  # engine starts used so far
        self.spool = 0.0  # actual thrust as a fraction of max thrust
        self.gimbal = 0.0  # actual gimbal angle (rad)
        self.result: FlightResult | None = None

    @property
    def done(self) -> bool:
        return self.result is not None

    def observe(self) -> dict:
        n = self.noise_rng.gauss
        return {
            "t": round(self.t, 6),
            "x": self.x + n(0, NOISE["x"]),
            "y": self.y + n(0, NOISE["y"]),
            "vx": self.vx + n(0, NOISE["vx"]),
            "vy": self.vy + n(0, NOISE["vy"]),
            "theta": self.theta + n(0, NOISE["theta"]),
            "omega": self.omega + n(0, NOISE["omega"]),
            "fuel": self.fuel,
            "throttle": self.spool,
            "gimbal": self.gimbal,
            "engine_on": self.engine_on,
            "starts_left": MAX_STARTS - self.starts,
        }

    def _finish(self, outcome: str, reason: str) -> None:
        self.result = FlightResult(
            outcome, reason, self.t, self.x, self.y, self.vx, self.vy, self.theta, self.omega, self.fuel
        )

    def step(self, action) -> None:
        if self.done:
            return
        throttle, gimbal_cmd, rcs = sanitize(action)
        if throttle > 0.0 and not self.engine_on and self.starts < MAX_STARTS and self.fuel > 0.0:
            self.engine_on = True
            self.starts += 1
        elif throttle == 0.0:
            self.engine_on = False
        h = DT / SUBSTEPS
        decay = math.exp(-h / SPOOL_TIME)
        for _ in range(SUBSTEPS):
            if self.fuel <= 0.0:
                self.engine_on = False
            target = throttle if self.engine_on else 0.0
            self.spool = target + (self.spool - target) * decay
            move = min(max(gimbal_cmd - self.gimbal, -GIMBAL_RATE * h), GIMBAL_RATE * h)
            self.gimbal += move

            mass = self.dry_mass + self.fuel
            thrust = self.spool * self.max_thrust if self.fuel > 0.0 else 0.0
            wind = self.sc.wind + self.gust(self.t)
            rvx, rvy = self.vx - wind, self.vy
            speed = math.hypot(rvx, rvy)
            drag = 0.5 * RHO * self.sc.drag_area * speed
            direction = self.theta - self.gimbal
            ax = (thrust * math.sin(direction) - drag * rvx) / mass
            ay = (thrust * math.cos(direction) - drag * rvy) / mass - G
            torque = thrust * math.sin(self.gimbal) * ENGINE_ARM + rcs * RCS_TORQUE
            alpha = torque / (mass * GYRATION_RADIUS**2)

            self.vx += ax * h
            self.vy += ay * h
            self.x += self.vx * h
            self.y += self.vy * h
            self.omega += alpha * h
            self.theta += self.omega * h
            self.fuel = max(0.0, self.fuel - thrust / (ISP * G0) * h)
            self.t += h

            if self.y <= 0.0:
                self._touchdown()
                return
            if abs(self.theta) > MAX_TILT:
                self._finish("lost", "tilted past 60 degrees")
                return
            if abs(self.x) > 2000.0 or self.y > 3000.0:
                self._finish("lost", "left the flight area")
                return
        if self.t >= TIME_LIMIT - 1e-9:
            self._finish("timeout", f"no touchdown within {TIME_LIMIT:.0f} s")

    def _touchdown(self) -> None:
        problems = []
        if abs(self.x) > PAD_HALF_WIDTH:
            problems.append(f"|x|={abs(self.x):.2f} m > {PAD_HALF_WIDTH}")
        if abs(self.vy) > MAX_TOUCHDOWN_VY:
            problems.append(f"|vy|={abs(self.vy):.2f} m/s > {MAX_TOUCHDOWN_VY}")
        if abs(self.vx) > MAX_TOUCHDOWN_VX:
            problems.append(f"|vx|={abs(self.vx):.2f} m/s > {MAX_TOUCHDOWN_VX}")
        if abs(self.theta) > MAX_TOUCHDOWN_TILT:
            problems.append(f"|tilt|={math.degrees(abs(self.theta)):.1f} deg > 5")
        if abs(self.omega) > MAX_TOUCHDOWN_RATE:
            problems.append(f"|rate|={math.degrees(abs(self.omega)):.1f} deg/s > 10")
        if problems:
            self._finish("crashed", "; ".join(problems))
        else:
            self._finish("landed", "")


def fly(controller, scenario: Scenario) -> FlightResult:
    """Fly one scenario with a controller object that has an act(obs) method."""
    flight = Flight(scenario)
    while not flight.done:
        try:
            action = controller.act(flight.observe())
        except Exception as exc:  # a crashing controller loses the vehicle
            flight._finish("error", f"controller raised {type(exc).__name__}: {exc}")
            break
        flight.step(action)
    return flight.result
