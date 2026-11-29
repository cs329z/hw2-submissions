"""Forecasting model for system_1 and system_2.

Fitted kinetic models incorporating reaction dynamics, enzyme inactivation /
depletion, and response curves anchored at the boundary of observation.
"""
import math

SYS1_MODELS = {
    ('run_1', 'ch_1'): {
        'a': 3.0333152728361044,
        'b': 1.308672310893236,
        'c': 0.045364132321558066,
        't_last': 90.0,
        'v_last': 3.10554,
        'r_last': 0.05015964226959513,
        'r_decay': 0.02,
    },
    ('run_2', 'ch_1'): {
        'a': 2.5171100000000006,
        'b': -3.213482633790932,
        'c': 0.04427339083449107,
        't_last': 90.0,
        'v_last': 2.24951,
        'r_last': -0.20782990898726972,
        'r_decay': 0.02,
    },
    ('run_2', 'ch_2'): {
        'a': 0.2918289387297979,
        'b': 4.957056482815709,
        'c': 0.02295257400988318,
        't_last': 90.0,
        'v_last': 0.90185,
        'r_last': -0.018164581080050368,
        'r_decay': 0.02,
    },
    ('run_3', 'ch_1'): {
        'a': 1.8829522435770745,
        'b': -1.6023583481506674,
        'c': 0.013708943338141629,
        't_last': 90.0,
        'v_last': 1.411,
        'r_last': -0.005373459127052005,
        'r_decay': 0.02,
    },
    ('run_3', 'ch_2'): {
        'a': 1.036650803290459,
        'b': 2.2457629970585553,
        'c': 0.015573949912415425,
        't_last': 90.0,
        'v_last': 1.598,
        'r_last': 0.008466910217452606,
        'r_decay': 0.02,
    },
    ('run_4', 'ch_1'): {
        'a': 0.37791500000000006,
        'b': -0.30684928930685607,
        'c': 0.029198225890607065,
        't_last': 90.0,
        'v_last': 0.332696,
        'r_last': -0.023053957567555017,
        'r_decay': 0.02,
    },
    ('run_4', 'ch_3'): {
        'a': 1.6674598960137696,
        'b': 4.077933313801151,
        'c': 0.018255958526834166,
        't_last': 90.0,
        'v_last': 2.47124,
        'r_last': 0.01514058666849838,
        'r_decay': 0.02,
    },
    ('run_4', 'ch_4'): {
        'a': 1.502057243414184,
        'b': -1.1346160033970092,
        'c': 0.02581332401075337,
        't_last': 90.0,
        'v_last': 1.34264,
        'r_last': -0.04827060584032061,
        'r_decay': 0.02,
    },
    ('run_5', 'ch_4'): {
        'a': 1.1299318289166795,
        'b': 1.7635544298770733,
        'c': 0.10295675234654972,
        't_last': 90.0,
        'v_last': 1.14232,
        'r_last': 0.012221381309222235,
        'r_decay': 0.02,
    },
    ('run_6', 'ch_4'): {
        'a': 35.97439345947943,
        'b': -35.94152048461282,
        'c': 0.00010000010675595526,
        't_last': 90.0,
        'v_last': 0.374,
        'r_last': 0.019104273031201102,
        'r_decay': 0.02,
    },
    ('run_6', 'ch_5'): {
        'a': 0.0,
        'b': 2.93196495255504,
        'c': 0.0011522608849452857,
        't_last': 90.0,
        'v_last': 2.581,
        'r_last': -0.06214461639346913,
        'r_decay': 0.02,
    },
}

SYS2_MODELS = {
    ('run_1', 'ch_1'): {
        'y0': 8.37839739904015,
        'A': 92.10189177541426,
        'k_act': 0.3721710352471827,
        'k_dec': 0.0032762796682562706,
        't_last': 120.0,
        'v_last': 65.2481,
        'r_last': -5.292175731668522,
        'r_decay': 0.01,
    },
    ('run_1', 'ch_2'): {
        'y0': 1.9054652431411696,
        'A': 92.54063298609816,
        'k_act': 0.17021801225332278,
        'k_dec': 0.006093429140171147,
        't_last': 120.0,
        'v_last': 43.9813,
        'r_last': -2.4663327077892916,
        'r_decay': 0.01,
    },
    ('run_1', 'ch_3'): {
        'y0': 14.950468461277529,
        'A': 34.071013569883995,
        'k_act': 0.2850963209401527,
        'k_dec': 0.002985737003667639,
        't_last': 120.0,
        'v_last': 39.2358,
        'r_last': 0.4740724345088694,
        'r_decay': 0.01,
    },
}


def predict(system, run, channel, time):
    """Predicted measured value of `channel` in `run` of `system` at `time`."""
    t = float(time)
    key = (str(run), str(channel))

    if system == "system_1":
        m = SYS1_MODELS.get(key)
        if m is None:
            return 0.0
        # Exponential kinetic curve: a + b * exp(-c * t)
        val = m['a'] + m['b'] * math.exp(-m['c'] * t)
        # Residual anchor smoothing from the last visible point
        if t >= m['t_last']:
            val += m['r_last'] * math.exp(-m['r_decay'] * (t - m['t_last']))
        return max(0.0, float(val))

    elif system == "system_2":
        m = SYS2_MODELS.get(key)
        if m is None:
            return 0.0
        # Bi-exponential impulse-decay curve: y0 + A * (exp(-k_dec * t) - exp(-k_act * t))
        val = m['y0'] + m['A'] * (math.exp(-m['k_dec'] * t) - math.exp(-m['k_act'] * t))
        # Residual anchor smoothing from the last visible point
        if t >= m['t_last']:
            val += m['r_last'] * math.exp(-m['r_decay'] * (t - m['t_last']))
        return max(0.0, float(val))

    return 0.0
