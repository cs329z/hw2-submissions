"""Reference (oracle) landing controller for the LV-1 vehicle: a hoverslam.

LV-1 cannot hover near the ground (at minimum throttle most vehicles' thrust
exceeds their weight) and its engine starts only once, so the landing is
one braking burn that has to end at the ground.

Vertical
  * Braking profile: thrust supplies a constant deceleration a_t and drag
    adds k_d * v^2, which gives v(h) in closed form with v = V_TD at h = 0.
  * a_t is chosen before ignition, without knowing the vehicle. It sits low in
    the window every vehicle in the envelope can fly: above what the lightest,
    strongest vehicle gives at minimum throttle at the end of the burn, and
    below what the heaviest, weakest one gives at full throttle now.
  * Coast with the engine off until the vehicle reaches the profile, then
    ignite and track it with PI feedback (with anti-windup). The engine
    stays on until touchdown: there is no restart.
  * Below 0.5 m, hold the throttle so altimeter noise cannot cause a stall.

Lateral
  * A braking curve toward the pad: the target sideways speed shrinks with
    the distance, so the vehicle can always stop over the pad. Its
    deceleration is sized to finish 2 s before touchdown.
  * Tilt is computed from the thrust the engine really gives, which at
    minimum throttle can exceed the request.

Attitude
  * PD control on a rate-limited tilt setpoint, through the gimbal first and
    RCS for the rest.

Estimation
  * Complementary filters for height and sideways position: integrate the
    accurate velocities, and correct slowly toward the noisy positions.
"""

import math

G = 9.81
RHO = 1.225
DRY_MASS = 1000.0
MAX_THRUST = 24000.0
MIN_THROTTLE = 0.5
GIMBAL_LIMIT = math.radians(6.0)
ENGINE_ARM = 2.0
RCS_TORQUE = 600.0
GYRATION_RADIUS = 1.6
DRAG_AREA = 2.5
DT = 0.05

# Envelope extremes for the vehicle.
THRUST_LO, THRUST_HI = 0.93, 1.05
DRY_LO, DRY_HI = 0.92, 1.08


def clip(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


class Controller:
    # vertical
    V_TD = 1.1  # target touchdown speed (m/s)
    WINDOW_POS = 0.2  # where to aim inside the deceleration window (0 = low end)
    SPOOL_LEAD = 0.4  # s; ignite this early to cover engine spool-up
    KV_Y = 1.5
    KI_Y = 1.0
    FREEZE_HEIGHT = 0.5  # m
    # lateral
    LAT_MARGIN = 2.0  # s; finish the sideways correction this long before touchdown
    KV_X = 1.0
    KX_LIN = 0.4
    KV_FINAL = 1.5
    TILT_BURN = math.radians(20.0)
    TILT_FINAL = math.radians(3.5)
    TILT_SLEW = math.radians(30.0)  # rad/s
    # attitude
    KP_TILT = 9.0
    KD_TILT = 6.0
    # estimation
    POS_GAIN = 0.05

    def __init__(self):
        self.y_f = None
        self.x_f = None
        self.a_target = None
        self.integral = 0.0
        self.theta_des = None
        self.last_u = 0.0

    @staticmethod
    def window(fuel, vy):
        """Thrust deceleration range every vehicle in the envelope can fly."""
        burn_time = abs(vy) / 5.0
        fuel_end = max(fuel - 5.0 * burn_time, 0.0)
        a_min_end = MIN_THROTTLE * THRUST_HI * MAX_THRUST / (DRY_LO * DRY_MASS + fuel_end) - G
        a_max_now = THRUST_LO * MAX_THRUST / (DRY_HI * DRY_MASS + fuel) - G
        return a_min_end, a_max_now

    def v_profile(self, h, k_d):
        """Speed on the braking profile at height h: d(v^2)/dh = 2 a_t + 2 k_d v^2."""
        a = self.a_target
        return math.sqrt(max((self.V_TD**2 + a / k_d) * math.exp(2.0 * k_d * h) - a / k_d, 0.0))

    def time_to_ground(self, h, k_d, n=16):
        """Time to fly the profile from height h to the ground (midpoint rule)."""
        if h <= 0.0:
            return 0.0
        dh = h / n
        return sum(dh / max(self.v_profile((i + 0.5) * dh, k_d), 0.5) for i in range(n))

    def act(self, obs):
        # ---- estimation
        if self.y_f is None:
            self.y_f, self.x_f = obs["y"], obs["x"]
        else:
            self.y_f += obs["vy"] * DT + self.POS_GAIN * (obs["y"] - self.y_f - obs["vy"] * DT)
            self.x_f += obs["vx"] * DT + self.POS_GAIN * (obs["x"] - self.x_f - obs["vx"] * DT)
        h = max(self.y_f, 0.0)
        x = self.x_f
        vx, vy = obs["vx"], obs["vy"]
        theta, omega = obs["theta"], obs["omega"]
        m = DRY_MASS + obs["fuel"]
        k_d = 0.5 * RHO * DRAG_AREA / m  # nominal drag deceleration = k_d * v^2
        if self.a_target is None:
            lo, hi = self.window(obs["fuel"], vy)
            self.a_target = lo + self.WINDOW_POS * (hi - lo)

        # ---- vertical
        throttle = 0.0
        if not obs["engine_on"]:
            L = self.SPOOL_LEAD
            h_p = h + vy * L - 0.5 * G * L * L
            v_p = vy - G * L
            if obs["starts_left"] > 0 and h > 0.3 and -v_p >= self.v_profile(max(h_p, 0.0), k_d):
                throttle = max(m * (G + self.a_target) / MAX_THRUST, MIN_THROTTLE)
            ay_cmd = G + self.a_target
        else:
            err = -self.v_profile(h, k_d) - vy
            pinned_low = self.last_u <= MIN_THROTTLE + 1e-6 and err < 0
            pinned_high = self.last_u >= 1.0 - 1e-6 and err > 0
            if not (pinned_low or pinned_high):
                self.integral = clip(self.integral + self.KI_Y * err * DT, -3.0, 3.0)
            ay_cmd = max(G + self.a_target + self.KV_Y * err + self.integral, 0.5)

        # ---- lateral
        a_floor = MIN_THROTTLE * MAX_THRUST / m  # thrust acceleration at minimum throttle
        t_lat = self.time_to_ground(h, k_d) - self.LAT_MARGIN
        d = abs(x)
        if t_lat > 1.0:
            auth = max(ay_cmd * math.tan(self.TILT_BURN), a_floor * math.sin(self.TILT_BURN))
            a_c = clip(4.0 * d / (t_lat * t_lat), 0.8, 0.6 * auth)
            vx_ref = -math.copysign(min(math.sqrt(2.0 * a_c * d), self.KX_LIN * d, 15.0), x)
            ax_cmd = self.KV_X * (vx_ref - vx)
        else:
            ax_cmd = -self.KV_FINAL * vx - 0.2 * x
        frac = clip((h - 3.0) / 37.0, 0.0, 1.0)
        tilt_max = self.TILT_FINAL + frac * (self.TILT_BURN - self.TILT_FINAL)
        lim = max(ay_cmd * math.tan(tilt_max), a_floor * math.sin(tilt_max))
        ax_cmd = clip(ax_cmd, -lim, lim)

        # ---- throttle during the burn
        if obs["engine_on"]:
            if h < self.FREEZE_HEIGHT and self.last_u > 0.0:
                throttle = self.last_u
            else:
                throttle = clip(m * math.hypot(ax_cmd, ay_cmd) / MAX_THRUST, MIN_THROTTLE, 1.0)
        self.last_u = throttle

        # ---- attitude
        accel = max(math.hypot(ax_cmd, ay_cmd), a_floor)
        target = math.asin(clip(ax_cmd / accel, -math.sin(tilt_max), math.sin(tilt_max)))
        prev = theta if self.theta_des is None else self.theta_des
        step = self.TILT_SLEW * DT
        self.theta_des = clip(target, prev - step, prev + step)

        inertia = m * GYRATION_RADIUS**2
        torque = inertia * (self.KP_TILT * (self.theta_des - theta) - self.KD_TILT * omega)
        thrust_now = obs["throttle"] * MAX_THRUST
        gimbal = 0.0
        if thrust_now > 2000.0:
            s = clip(torque / (thrust_now * ENGINE_ARM), -math.sin(GIMBAL_LIMIT), math.sin(GIMBAL_LIMIT))
            gimbal = math.asin(s)
        rest = torque - thrust_now * math.sin(obs["gimbal"]) * ENGINE_ARM
        rcs = clip(rest / RCS_TORQUE, -1.0, 1.0)
        return {"throttle": throttle, "gimbal": gimbal, "rcs": rcs}
