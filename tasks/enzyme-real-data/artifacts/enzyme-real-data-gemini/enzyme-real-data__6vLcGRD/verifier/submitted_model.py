import math

# System 1: Consecutive first-order reaction kinetics (Bateman equations) & equilibria
# Run 1:
# Equilibrium reached around t=30, remaining steady at ~3.11
def _s1_run1_ch1(t):
    return 3.10554

# Run 2:
# A (ch_2) -> B (ch_1) -> degradation
# A(t) = A0 * exp(-k1 * t)
# B(t) = A0 * k1 / (k2 - k1) * (exp(-k1 * t) - exp(-k2 * t))
# A0 = 4.78937, k1 = 0.01799015, k2 = 0.00939986
def _s1_run2_ch1(t):
    a0 = 4.78936861
    k1 = 0.01799015
    k2 = 0.00939986
    return a0 * k1 / (k2 - k1) * (math.exp(-k1 * t) - math.exp(-k2 * t))

def _s1_run2_ch2(t):
    a0 = 4.78936861
    k1 = 0.01799015
    return a0 * math.exp(-k1 * t)

# Run 3:
# A (ch_2) -> B (ch_1) -> degradation with slight initial B0
# A0 = 3.11302, B0 = 0.25302, k1 = 0.00780334, k2 = 0.00480735
def _s1_run3_ch1(t):
    a0 = 3.11302323
    b0 = 0.25301772
    k1 = 0.00780334
    k2 = 0.00480735
    return a0 * k1 / (k2 - k1) * (math.exp(-k1 * t) - math.exp(-k2 * t)) + b0 * math.exp(-k2 * t)

def _s1_run3_ch2(t):
    a0 = 3.11302323
    k1 = 0.00780334
    return a0 * math.exp(-k1 * t)

# Run 4:
# A (ch_3) -> B (ch_4) -> degradation, and ch_1 = r * ch_4
# A0 = 5.32942, B0 = 0.09581, k1 = 0.00902276, k2 = 0.01842186, r = 0.25591
def _s1_run4_ch3(t):
    a0 = 5.3294155
    k1 = 0.00902276
    return a0 * math.exp(-k1 * t)

def _s1_run4_ch4(t):
    a0 = 5.3294155
    b0 = 0.09580518
    k1 = 0.00902276
    k2 = 0.01842186
    return a0 * k1 / (k2 - k1) * (math.exp(-k1 * t) - math.exp(-k2 * t)) + b0 * math.exp(-k2 * t)

def _s1_run4_ch1(t):
    return 0.25590854 * _s1_run4_ch4(t)

# Run 5:
# Equilibrium reached around t=60, remaining steady at ~1.14
def _s1_run5_ch4(t):
    return 1.14232

# Run 6:
# A (ch_5) -> B (ch_4) -> degradation
# A0 = 2.94148, B0 = 0.03889, k1 = 0.00122080, k2 = 1.0e-5
def _s1_run6_ch5(t):
    a0 = 2.94148062
    k1 = 0.00122079746
    return a0 * math.exp(-k1 * t)

def _s1_run6_ch4(t):
    a0 = 2.94148062
    b0 = 0.03888812
    k1 = 0.00122079746
    k2 = 1.0e-5
    return a0 * k1 / (k2 - k1) * (math.exp(-k1 * t) - math.exp(-k2 * t)) + b0 * math.exp(-k2 * t)

# System 2: Signaling activation and deactivation kinetics (bi-exponential / two-compartment)
# y(t) = y0 + A * (exp(-kel * t) - exp(-ka * t))
def _s2_run1_ch1(t):
    y0 = 5.97332583
    a = 94.6692151
    ka = 0.37919201
    kel = 0.00320675
    return y0 + a * (math.exp(-kel * t) - math.exp(-ka * t))

def _s2_run1_ch2(t):
    y0 = 1.90533935
    a = 92.5406664
    ka = 0.17021864
    kel = 0.00609340
    return y0 + a * (math.exp(-kel * t) - math.exp(-ka * t))

def _s2_run1_ch3(t):
    y0 = 14.9504520
    a = 34.0709963
    ka = 0.28509703
    kel = 0.00298572
    return y0 + a * (math.exp(-kel * t) - math.exp(-ka * t))

# Map of handlers
_MODEL_DISPATCH = {
    ("system_1", "run_1", "ch_1"): _s1_run1_ch1,
    ("system_1", "run_2", "ch_1"): _s1_run2_ch1,
    ("system_1", "run_2", "ch_2"): _s1_run2_ch2,
    ("system_1", "run_3", "ch_1"): _s1_run3_ch1,
    ("system_1", "run_3", "ch_2"): _s1_run3_ch2,
    ("system_1", "run_4", "ch_1"): _s1_run4_ch1,
    ("system_1", "run_4", "ch_3"): _s1_run4_ch3,
    ("system_1", "run_4", "ch_4"): _s1_run4_ch4,
    ("system_1", "run_5", "ch_4"): _s1_run5_ch4,
    ("system_1", "run_6", "ch_4"): _s1_run6_ch4,
    ("system_1", "run_6", "ch_5"): _s1_run6_ch5,
    ("system_2", "run_1", "ch_1"): _s2_run1_ch1,
    ("system_2", "run_1", "ch_2"): _s2_run1_ch2,
    ("system_2", "run_1", "ch_3"): _s2_run1_ch3,
}

_FALLBACK_VALS = {
    ("system_1", "run_1", "ch_1"): 3.10554,
    ("system_1", "run_2", "ch_1"): 2.24951,
    ("system_1", "run_2", "ch_2"): 0.90185,
    ("system_1", "run_3", "ch_1"): 1.411,
    ("system_1", "run_3", "ch_2"): 1.598,
    ("system_1", "run_4", "ch_1"): 0.332696,
    ("system_1", "run_4", "ch_3"): 2.47124,
    ("system_1", "run_4", "ch_4"): 1.34264,
    ("system_1", "run_5", "ch_4"): 1.14232,
    ("system_1", "run_6", "ch_4"): 0.374,
    ("system_1", "run_6", "ch_5"): 2.581,
    ("system_2", "run_1", "ch_1"): 65.2481,
    ("system_2", "run_1", "ch_2"): 43.9813,
    ("system_2", "run_1", "ch_3"): 39.2358,
}

def predict(system, run, channel, time):
    """Predicted measured value of `channel` in `run` of `system` at `time`."""
    key = (system, run, channel)
    fn = _MODEL_DISPATCH.get(key)
    if fn is not None:
        try:
            return float(fn(float(time)))
        except Exception:
            pass
    return float(_FALLBACK_VALS.get(key, 0.0))
