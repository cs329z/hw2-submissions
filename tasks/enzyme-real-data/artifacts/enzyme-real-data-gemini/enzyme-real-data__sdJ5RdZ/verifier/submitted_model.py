import math

SYS1_PARAMS = {('run_1', 'ch_1'): {'t_last': 90.0, 'y_last': 3.10554, 'slope': -0.0005855666666666644, 'gamma': 0.08}, ('run_2', 'ch_1'): {'t_last': 90.0, 'y_last': 2.24951, 'slope': 0.0036561999999999966, 'gamma': 0.08}, ('run_2', 'ch_2'): {'t_last': 90.0, 'y_last': 0.90185, 'slope': -0.0266455, 'gamma': 0.08}, ('run_3', 'ch_1'): {'t_last': 90.0, 'y_last': 1.411, 'slope': 0.009523333333333335, 'gamma': 0.08}, ('run_3', 'ch_2'): {'t_last': 90.0, 'y_last': 1.598, 'slope': -0.01112333333333333, 'gamma': 0.08}, ('run_4', 'ch_1'): {'t_last': 90.0, 'y_last': 0.332696, 'slope': 0.0011360499999999996, 'gamma': 0.08}, ('run_4', 'ch_3'): {'t_last': 90.0, 'y_last': 2.47124, 'slope': -0.025771733333333338, 'gamma': 0.08}, ('run_4', 'ch_4'): {'t_last': 90.0, 'y_last': 1.34264, 'slope': 0.005486766666666667, 'gamma': 0.08}, ('run_5', 'ch_4'): {'t_last': 90.0, 'y_last': 1.14232, 'slope': -0.00045980000000000044, 'gamma': 0.08}, ('run_6', 'ch_4'): {'t_last': 90.0, 'y_last': 0.374, 'slope': 0.004659999999999999, 'gamma': 0.08}, ('run_6', 'ch_5'): {'t_last': 90.0, 'y_last': 2.581, 'slope': -0.005826666666666669, 'gamma': 0.08}}

SYS2_PARAMS = {('run_1', 'ch_1'): [92.10189243702156, 0.0032762806081726697, 0.3721708517384889, 8.378402356901779], ('run_1', 'ch_2'): [92.54052143874823, 0.006093380408540558, 0.17021964855565663, 1.905325178959437], ('run_1', 'ch_3'): [34.07101335503694, 0.002985735400185324, 0.2850965223038779, 14.950465080916969]}

def predict(system, run, channel, time):
    """Predicted measured value of `channel` in `run` of `system` at `time`."""
    t = float(time)
    if system == "system_1":
        p = SYS1_PARAMS.get((run, channel))
        if p is None:
            return 0.0
        dt = t - p['t_last']
        if dt <= 0:
            return float(p['y_last'])
        gamma = p['gamma']
        val = p['y_last'] + p['slope'] * (1.0 - math.exp(-gamma * dt)) / gamma
        return float(max(0.0, val))
    elif system == "system_2":
        p = SYS2_PARAMS.get((run, channel))
        if p is None:
            return 0.0
        A, k1, k2, y0 = p
        val = y0 + A * (math.exp(-k1 * t) - math.exp(-k2 * t))
        return float(max(0.0, val))
    return 0.0
