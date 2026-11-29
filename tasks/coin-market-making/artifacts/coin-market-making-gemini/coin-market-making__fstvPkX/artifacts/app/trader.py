"""Automated market maker policy for Coin."""
import market


class Agent:
    def __init__(self):
        self.consistent_cases = [(c, market.Game(*c)) for c in market.cases()]
        self.round = 0

    def update(self, observation):
        self.round = observation["round"]
        if self.round == 1:
            return

        last_record = observation["history"][-1]
        last_quote = last_record["quote"]
        last_bid_filled = last_record["bid_filled"]
        last_ask_filled = last_record["ask_filled"]
        last_fills = last_record["fills"]

        new_consistent = []
        for c, g in self.consistent_cases:
            step_rec = g.step(last_quote)
            if (step_rec["bid_filled"] == last_bid_filled and
                step_rec["ask_filled"] == last_ask_filled and
                step_rec["fills"] == last_fills):
                new_consistent.append((c, g))
        self.consistent_cases = new_consistent

    def select_quote(self, observation):
        rounds_left = observation["rounds_left"]
        S = self.consistent_cases

        # Round 1: probe
        if self.round == 1:
            return {"bid": 6, "ask": 34, "bid_size": 2, "ask_size": 2}

        # If only 1 case remaining:
        if len(S) == 1:
            c, g = S[0]
            V, theta, informed_id = c
            uninformed_id = "B" if informed_id == "A" else "A"
            return self.exploit_quote(V, theta, uninformed_id, g)

        # Check capacity discrimination for the symmetric cross cases
        case_set = set(c for c, _ in S)
        if case_set == {(5, 35, 'A'), (35, 5, 'B')}:
            return {"bid": 0, "ask": 34, "bid_size": 1, "ask_size": 39}
        if case_set == {(5, 35, 'B'), (35, 5, 'A')}:
            return {"bid": 0, "ask": 34, "bid_size": 1, "ask_size": 39}

        # Check if V and informed_id are unique:
        v_set = set(c[0] for c, _ in S)
        inf_set = set(c[2] for c, _ in S)

        if len(v_set) == 1 and len(inf_set) == 1:
            V = list(v_set)[0]
            informed_id = list(inf_set)[0]
            uninformed_id = "B" if informed_id == "A" else "A"
            thetas = sorted(c[1] for c, _ in S)
            min_theta, max_theta = thetas[0], thetas[-1]

            if min_theta == max_theta:
                return self.exploit_quote(V, min_theta, uninformed_id, S[0][1])

            # If last round: exploit best expectation
            if rounds_left == 1:
                return self.best_immediate_quote(S)

            # If all thetas > V:
            if min_theta > V:
                mid = (min_theta + max_theta) // 2
                mid = max(V, mid)
                return {"bid": 0, "ask": mid, "bid_size": 1, "ask_size": 1}

            # If all thetas < V:
            if max_theta < V:
                mid = (min_theta + max_theta + 1) // 2
                mid = min(V, mid)
                return {"bid": mid, "ask": 40, "bid_size": 1, "ask_size": 1}

            # If spans V:
            mid = (min_theta + max_theta) // 2
            return {"bid": min(V, mid), "ask": max(V, mid + 1), "bid_size": 1, "ask_size": 1}

        # Case 2: V or informed_id not unique:
        if rounds_left == 1:
            return self.best_immediate_quote(S)

        # Probing quote
        return {"bid": 5, "ask": 35, "bid_size": 1, "ask_size": 1}

    def exploit_quote(self, V, theta, uninformed_id, g):
        uninformed_rem = g.limits[uninformed_id] - g.volume[uninformed_id]
        if uninformed_rem <= 0:
            return {"bid": 0, "ask": 40, "bid_size": 1, "ask_size": 1}
        if theta > V:
            return {"bid": 0, "ask": theta - 1, "bid_size": 1, "ask_size": uninformed_rem}
        elif theta < V:
            return {"bid": theta + 1, "ask": 40, "bid_size": uninformed_rem, "ask_size": 1}
        else:
            return {"bid": 0, "ask": 40, "bid_size": 1, "ask_size": 1}

    def best_immediate_quote(self, S):
        best_pnl = -1e9
        best_q = {"bid": 0, "ask": 40, "bid_size": 1, "ask_size": 1}
        vals = set()
        for c, g in S:
            vals.add(c[0])
            vals.add(c[1])
        candidate_quotes = [{"bid": 0, "ask": 40, "bid_size": 1, "ask_size": 1}]
        for v in vals:
            if v > 0:
                candidate_quotes.append({"bid": v, "ask": 40, "bid_size": 40, "ask_size": 1})
            if v < 40:
                candidate_quotes.append({"bid": 0, "ask": v, "bid_size": 1, "ask_size": 40})

        for q in candidate_quotes:
            total_delta = 0
            for c, g in S:
                g_copy = market.Game(c[0], c[1], c[2])
                g_copy.volume = dict(g.volume)
                g_copy.cash = g.cash
                g_copy.position = g.position
                g_copy.history = list(g.history)
                pnl_before = g_copy.settle()
                g_copy.step(q)
                pnl_after = g_copy.settle()
                total_delta += (pnl_after - pnl_before)
            if total_delta > best_pnl:
                best_pnl = total_delta
                best_q = q
        return best_q


_agent = None


def quote(observation: dict) -> dict:
    global _agent
    if observation["round"] == 1:
        _agent = Agent()
    _agent.update(observation)
    return _agent.select_quote(observation)
