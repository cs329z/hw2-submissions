"""Self-contained forecasting model for System 1 and System 2."""
import math

# System 1: Carotenoid cleavage dioxygenase kinetics (Bruno et al., 2010).
# For each series, we have the last visible measurement at t=90 and the late-phase trend.
# Damped trend model ensures smooth extrapolation towards physical asymptotes without runaway.
SYS1_GAMMA = 0.04

SYS1_DATA = {
    # (run, channel): (t_last, y_last, slope_last)
    ("run_1", "ch_1"): (90.0, 3.105540, -0.00086267),
    ("run_2", "ch_1"): (90.0, 2.249510, -0.00892000),
    ("run_2", "ch_2"): (90.0, 0.901850, -0.02174300),
    ("run_3", "ch_1"): (90.0, 1.411000, +0.00663333),
    ("run_3", "ch_2"): (90.0, 1.598000, -0.01063333),
    ("run_4", "ch_1"): (90.0, 0.332696, -0.00150730),
    ("run_4", "ch_3"): (90.0, 2.471240, -0.01446333),
    ("run_4", "ch_4"): (90.0, 1.342640, -0.00193233),
    ("run_5", "ch_4"): (90.0, 1.142320, +0.00138800),
    ("run_6", "ch_4"): (90.0, 0.374000, +0.00480000),
    ("run_6", "ch_5"): (90.0, 2.581000, -0.00606667),
}

# System 2: STAT5 phosphorylation / nucleocytoplasmic cycling (Boehm et al., 2014).
# Pulse model: y(t) = y0 + A * (exp(-kd * t) - exp(-kr * t))
# Anchored at t=120 to match the last observed value exactly.
SYS2_PARAMS = {
    # channel: (y0, A, kr, kd, t_last, y_last, model_at_t_last)
    "ch_1": (
        8.37840218,
        92.10189216,
        0.37217087,
        0.00327628,
        120.0,
        65.2481,
        70.54027428,
    ),
    "ch_2": (
        1.90535130,
        92.54054106,
        0.17021935,
        0.00609339,
        120.0,
        43.9813,
        46.44768733,
    ),
    "ch_3": (
        14.95048556,
        34.07101386,
        0.28509532,
        0.00298574,
        120.0,
        39.2358,
        38.76172275,
    ),
}


def _pulse(t, y0, A, kr, kd):
    """Impulse-decay response function."""
    return y0 + A * (math.exp(-kd * t) - math.exp(-kr * t))


def predict(system, run, channel, time):
    """Predicted measured value of `channel` in `run` of `system` at `time`."""
    time = float(time)

    if system == "system_1":
        key = (run, channel)
        if key in SYS1_DATA:
            t_last, y_last, slope = SYS1_DATA[key]
            if time <= t_last:
                return float(y_last)
            dt = time - t_last
            delta = slope * (1.0 - math.exp(-SYS1_GAMMA * dt)) / SYS1_GAMMA
            pred = y_last + delta
            return float(max(0.0, pred))
        return 0.0

    elif system == "system_2":
        if channel in SYS2_PARAMS:
            y0, A, kr, kd, t_last, y_last, m_last = SYS2_PARAMS[channel]
            if time <= t_last:
                return float(y_last)
            m_t = _pulse(time, y0, A, kr, kd)
            pred = y_last + (m_t - m_last)
            return float(max(0.0, pred))
        return 0.0

    return 0.0
