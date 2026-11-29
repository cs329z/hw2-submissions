"""Policy for the Coin arcade game."""
from copy import deepcopy
from market import Game, cases


class Policy:
    def __init__(self):
        self.active_games = {(v, th, b): Game(v, th, b) for v, th, b in cases()}
        self.round = 0

    def quote(self, obs):
        self.round = obs["round"]

        # 1. Filter surviving games based on observed fills from last round
        if obs["history"]:
            last_record = obs["history"][-1]
            last_quote = last_record["quote"]
            observed_fills = [(f["bot_id"], f["side"], f["price"], f["size"]) for f in last_record["fills"]]
            surviving = {}
            for k, g in self.active_games.items():
                res = g.step(last_quote)
                sim_fills = [(f["bot_id"], f["side"], f["price"], f["size"]) for f in res["fills"]]
                if sim_fills == observed_fills:
                    surviving[k] = g
            self.active_games = surviving

        # 2. Decision making
        # Round 1 probe: 1 lot at bid 6, 1 lot at ask 34
        if self.round == 1:
            return {"bid": 6, "ask": 34, "bid_size": 1, "ask_size": 1}

        possible_V = set(k[0] for k in self.active_games)
        possible_thetas = sorted(set(k[1] for k in self.active_games))

        # If V is not unique (which only happens after an ambiguous fill in round 1):
        if len(possible_V) > 1:
            if self.round == 2:
                # Distinguishes theta in [36, 40] vs [0, 4] safely
                return {"bid": 5, "ask": 35, "bid_size": 1, "ask_size": 1}
            else:
                # Distinguish remaining ambiguous cases via volume limit
                return {"bid": 6, "ask": 40, "bid_size": 40, "ask_size": 1}

        V = list(possible_V)[0]
        rounds_left = obs["rounds_left"]
        min_th = min(possible_thetas)
        max_th = max(possible_thetas)

        # Check remaining allowance of the uninformed bot
        uninf_bots = set("B" if k[2] == "A" else "A" for k in self.active_games)
        any_game = next(iter(self.active_games.values()))
        uninf_bot = next(iter(uninf_bots))
        rem_allowance = 40 - any_game.volume[uninf_bot]

        if rem_allowance <= 0:
            return {"bid": 0, "ask": 40, "bid_size": 1, "ask_size": 1}

        if V == 35:
            if max_th < 35:
                if min_th == max_th:
                    return {"bid": min_th + 1, "ask": 40, "bid_size": rem_allowance, "ask_size": 1}
                elif rounds_left <= 1:
                    return {"bid": max_th + 1, "ask": 40, "bid_size": rem_allowance, "ask_size": 1}
                else:
                    mid = (min_th + max_th + 1) // 2
                    return {"bid": mid, "ask": 40, "bid_size": 1, "ask_size": 1}
            elif min_th >= 35:
                if min_th == max_th:
                    if min_th > 35:
                        return {"bid": 0, "ask": min_th - 1, "bid_size": 1, "ask_size": rem_allowance}
                    else:
                        return {"bid": 0, "ask": 40, "bid_size": 1, "ask_size": 1}
                elif rounds_left <= 1:
                    if min_th > 35:
                        return {"bid": 0, "ask": min_th - 1, "bid_size": 1, "ask_size": rem_allowance}
                    else:
                        return {"bid": 0, "ask": 40, "bid_size": 1, "ask_size": 1}
                else:
                    mid = (min_th + max_th - 1) // 2
                    return {"bid": 0, "ask": max(35, mid), "bid_size": 1, "ask_size": 1}
            else:
                mid = (min_th + max_th + 1) // 2
                return {"bid": min(35, mid), "ask": 40, "bid_size": 1, "ask_size": 1}

        else:  # V == 5
            if min_th > 5:
                if min_th == max_th:
                    return {"bid": 0, "ask": min_th - 1, "bid_size": 1, "ask_size": rem_allowance}
                elif rounds_left <= 1:
                    return {"bid": 0, "ask": min_th - 1, "bid_size": 1, "ask_size": rem_allowance}
                else:
                    mid = (min_th + max_th - 1) // 2
                    return {"bid": 0, "ask": max(5, mid), "bid_size": 1, "ask_size": 1}
            elif max_th <= 5:
                if min_th == max_th:
                    if min_th < 5:
                        return {"bid": min_th + 1, "ask": 40, "bid_size": rem_allowance, "ask_size": 1}
                    else:
                        return {"bid": 0, "ask": 40, "bid_size": 1, "ask_size": 1}
                elif rounds_left <= 1:
                    if max_th < 5:
                        return {"bid": max_th + 1, "ask": 40, "bid_size": rem_allowance, "ask_size": 1}
                    else:
                        return {"bid": 0, "ask": 40, "bid_size": 1, "ask_size": 1}
                else:
                    mid = (min_th + max_th + 1) // 2
                    return {"bid": min(5, mid), "ask": 40, "bid_size": 1, "ask_size": 1}
            else:
                mid = (min_th + max_th - 1) // 2
                return {"bid": 0, "ask": max(5, mid), "bid_size": 1, "ask_size": 1}


_trader = None

def quote(observation):
    global _trader
    if observation["round"] == 1:
        _trader = Policy()
    return _trader.quote(observation)
