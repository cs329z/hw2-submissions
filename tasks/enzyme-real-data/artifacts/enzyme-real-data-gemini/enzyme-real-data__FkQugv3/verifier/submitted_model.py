import math

# Fitted kinetic model parameters for System 1 and System 2.
# Models:
# - 'exp_decay': y(t) = y0 * exp(-k * t)
# - 'plateau':   y(t) = y_inf + A * exp(-k * t)
# - 'bateman':   y(t) = (A / (k2 - k1)) * (exp(-k1 * t) - exp(-k2 * t))
# - 'biexp':     y(t) = y_inf + B * exp(-k_dec * t) - C * exp(-k_rise * t)

MODELS = {
    ('system_1', 'run_1', 'ch_1'): ('plateau', (3.0333185895231622, 1.308674572719797, 0.04536475966471486)),
    ('system_1', 'run_2', 'ch_1'): ('bateman', (0.07986806746091406, 0.012349596617401825, 0.012348887633058272)),
    ('system_1', 'run_2', 'ch_2'): ('exp_decay', (5.076819513611661, 0.019732950807238653)),
    ('system_1', 'run_3', 'ch_1'): ('bateman', (0.04034979711234156, 5.781300209282698e-17, 0.02658790062419545)),
    ('system_1', 'run_3', 'ch_2'): ('exp_decay', (3.119919169420788, 0.007856528977796186)),
    ('system_1', 'run_4', 'ch_1'): ('bateman', (0.013699261893108, 0.003151161326139773, 0.030710304014594878)),
    ('system_1', 'run_4', 'ch_3'): ('exp_decay', (5.375268074786233, 0.009234953153769328)),
    ('system_1', 'run_4', 'ch_4'): ('bateman', (0.060119163664850095, 1.1337513399105752e-16, 0.04356186561492804)),
    ('system_1', 'run_5', 'ch_4'): ('plateau', (1.129931904156494, 1.763554919949521, 0.10295681114504746)),
    ('system_1', 'run_6', 'ch_4'): ('bateman', (0.004491975937291272, 1.9797414809563493e-15, 0.0025083275630193302)),
    ('system_1', 'run_6', 'ch_5'): ('exp_decay', (2.931965207995019, 0.001152262760883313)),
    ('system_2', 'run_1', 'ch_1'): ('biexp', (1.2721658212683021e-14, 100.40650305265373, 91.90337871677933, 0.0029563376137660756, 0.3722122066286157)),
    ('system_2', 'run_1', 'ch_2'): ('biexp', (8.728909149164569, 86.37367732866996, 93.18481159814579, 0.006857858187023944, 0.16882253092217916)),
    ('system_2', 'run_1', 'ch_3'): ('biexp', (39.90921010982638, 14.819083128320559, 39.58211359169267, 0.030470756830444246, 0.23239303772394307)),
}

LAST_VALUES = {
    ('system_1', 'run_1', 'ch_1'): 3.10554,
    ('system_1', 'run_2', 'ch_1'): 2.24951,
    ('system_1', 'run_2', 'ch_2'): 0.90185,
    ('system_1', 'run_3', 'ch_1'): 1.411,
    ('system_1', 'run_3', 'ch_2'): 1.598,
    ('system_1', 'run_4', 'ch_1'): 0.332696,
    ('system_1', 'run_4', 'ch_3'): 2.47124,
    ('system_1', 'run_4', 'ch_4'): 1.34264,
    ('system_1', 'run_5', 'ch_4'): 1.14232,
    ('system_1', 'run_6', 'ch_4'): 0.374,
    ('system_1', 'run_6', 'ch_5'): 2.581,
    ('system_2', 'run_1', 'ch_1'): 65.2481,
    ('system_2', 'run_1', 'ch_2'): 43.9813,
    ('system_2', 'run_1', 'ch_3'): 39.2358,
}


def predict(system, run, channel, time):
    """Predicted measured value of `channel` in `run` of `system` at `time`."""
    key = (system, run, channel)
    if key not in MODELS:
        return float(LAST_VALUES.get(key, 0.0))

    mtype, params = MODELS[key]
    t = float(time)

    if mtype == 'exp_decay':
        y0, k = params
        val = y0 * math.exp(-k * t)
    elif mtype == 'plateau':
        y_inf, a, k = params
        val = y_inf + a * math.exp(-k * t)
    elif mtype == 'bateman':
        a, k1, k2 = params
        denom = k2 - k1
        if abs(denom) < 1e-6:
            val = a * t * math.exp(-0.5 * (k1 + k2) * t)
        else:
            val = (a / denom) * (math.exp(-k1 * t) - math.exp(-k2 * t))
    elif mtype == 'biexp':
        y_inf, b, c, k_dec, k_rise = params
        val = y_inf + b * math.exp(-k_dec * t) - c * math.exp(-k_rise * t)
    else:
        val = LAST_VALUES.get(key, 0.0)

    # Biological concentrations and percentages are non-negative
    return float(max(0.0, val))
