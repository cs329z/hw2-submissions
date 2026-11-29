class Strategy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.state = "R1"
        self.U = None
        self.I = None
        self.V = None
        self.theta_range = None
        self.U_rem = 40
        self.harvested = False

    def quote(self, obs):
        r = obs["round"]
        hist = obs["history"]

        if r == 1:
            self.reset()
            return {"bid": 6, "ask": 34, "bid_size": 2, "ask_size": 2}

        # Analyze after R1
        if r == 2:
            f1 = hist[0]["fills"]
            a_bid = any(f["bot_id"] == "A" and f["side"] == "bid" for f in f1)
            b_bid = any(f["bot_id"] == "B" and f["side"] == "bid" for f in f1)
            a_ask = any(f["bot_id"] == "A" and f["side"] == "ask" for f in f1)
            b_ask = any(f["bot_id"] == "B" and f["side"] == "ask" for f in f1)

            if a_bid and not (b_bid or a_ask or b_ask):
                self.V = 5; self.I = "A"; self.U = "B"; self.U_rem = 40
                self.theta_range = [6, 34]; self.state = "BINARY_SEARCH"

            elif b_bid and not (a_bid or a_ask or b_ask):
                self.V = 5; self.I = "B"; self.U = "A"; self.U_rem = 40
                self.theta_range = [6, 34]; self.state = "BINARY_SEARCH"

            elif a_ask and not (a_bid or b_bid or b_ask):
                self.V = 35; self.I = "A"; self.U = "B"; self.U_rem = 40
                self.theta_range = [6, 34]; self.state = "BINARY_SEARCH"

            elif b_ask and not (a_bid or b_bid or a_ask):
                self.V = 35; self.I = "B"; self.U = "A"; self.U_rem = 40
                self.theta_range = [6, 34]; self.state = "BINARY_SEARCH"

            else:
                return {"bid": 5, "ask": 35, "bid_size": 2, "ask_size": 2}

        if r == 3 and self.state not in ("BINARY_SEARCH", "DONE"):
            f1 = hist[0]["fills"]
            f2 = hist[1]["fills"]
            a_bid1 = any(f["bot_id"] == "A" and f["side"] == "bid" for f in f1)
            b_bid1 = any(f["bot_id"] == "B" and f["side"] == "bid" for f in f1)
            a_ask1 = any(f["bot_id"] == "A" and f["side"] == "ask" for f in f1)
            b_ask1 = any(f["bot_id"] == "B" and f["side"] == "ask" for f in f1)

            a_bid2 = any(f["bot_id"] == "A" and f["side"] == "bid" for f in f2)
            b_bid2 = any(f["bot_id"] == "B" and f["side"] == "bid" for f in f2)
            a_ask2 = any(f["bot_id"] == "A" and f["side"] == "ask" for f in f2)
            b_ask2 = any(f["bot_id"] == "B" and f["side"] == "ask" for f in f2)

            if a_bid1 and b_bid1:
                self.V = 5
                if a_bid2:
                    self.U = "A"; self.I = "B"; self.U_rem = 40 - 1 - 2
                    self.theta_range = [0, 4]; self.state = "BINARY_SEARCH"
                elif b_bid2:
                    self.U = "B"; self.I = "A"; self.U_rem = 40 - 1 - 2
                    self.theta_range = [0, 4]; self.state = "BINARY_SEARCH"
                else:
                    self.state = "DONE"
                    return {"bid": 0, "ask": 40, "bid_size": 1, "ask_size": 1}

            elif a_ask1 and b_ask1:
                self.V = 35
                if a_ask2:
                    self.U = "A"; self.I = "B"; self.U_rem = 40 - 1 - 2
                    self.theta_range = [36, 40]; self.state = "BINARY_SEARCH"
                elif b_ask2:
                    self.U = "B"; self.I = "A"; self.U_rem = 40 - 1 - 2
                    self.theta_range = [36, 40]; self.state = "BINARY_SEARCH"
                else:
                    self.state = "DONE"
                    return {"bid": 0, "ask": 40, "bid_size": 1, "ask_size": 1}

            elif a_bid1 and b_ask1:
                if b_ask2:
                    self.V = 5; self.U = "B"; self.I = "A"; self.U_rem = 40 - 2 - 2
                    self.theta_range = [36, 40]; self.state = "BINARY_SEARCH"
                elif a_bid2:
                    self.V = 35; self.U = "A"; self.I = "B"; self.U_rem = 40 - 2 - 2
                    self.theta_range = [0, 4]; self.state = "BINARY_SEARCH"
                else:
                    return {"bid": 6, "ask": 40, "bid_size": 45, "ask_size": 1}

            elif a_ask1 and b_bid1:
                if a_ask2:
                    self.V = 5; self.U = "A"; self.I = "B"; self.U_rem = 40 - 2 - 2
                    self.theta_range = [36, 40]; self.state = "BINARY_SEARCH"
                elif b_bid2:
                    self.V = 35; self.U = "B"; self.I = "A"; self.U_rem = 40 - 2 - 2
                    self.theta_range = [0, 4]; self.state = "BINARY_SEARCH"
                else:
                    return {"bid": 6, "ask": 40, "bid_size": 45, "ask_size": 1}

        # Check tie resolution in R4
        if r == 4 and self.state not in ("BINARY_SEARCH", "DONE"):
            f3 = hist[2]["fills"]
            a_traded = sum(f["size"] for f in f3 if f["bot_id"] == "A" and f["side"] == "bid")
            b_traded = sum(f["size"] for f in f3 if f["bot_id"] == "B" and f["side"] == "bid")

            if a_traded == 45:
                self.V = 5; self.U = "B"; self.I = "A"; self.U_rem = 38
                self.theta_range = [35, 35]; self.state = "BINARY_SEARCH"
            elif b_traded == 45:
                self.V = 5; self.U = "A"; self.I = "B"; self.U_rem = 38
                self.theta_range = [35, 35]; self.state = "BINARY_SEARCH"
            else:
                self.state = "DONE"
                return {"bid": 0, "ask": 40, "bid_size": 1, "ask_size": 1}

        if self.state == "DONE":
            return {"bid": 0, "ask": 40, "bid_size": 1, "ask_size": 1}

        # Update from previous probe
        last_q = hist[-1]["quote"]
        last_fills = hist[-1]["fills"]
        for f in last_fills:
            if f["bot_id"] == self.U:
                self.U_rem -= f["size"]

        if self.harvested or self.U_rem <= 0:
            self.state = "DONE"
            return {"bid": 0, "ask": 40, "bid_size": 1, "ask_size": 1}

        low, high = self.theta_range

        # If last round was a probe:
        if last_q["ask_size"] == 1 and last_q["ask"] != 40:
            p = last_q["ask"]
            u_bought = any(f["bot_id"] == self.U and f["side"] == "ask" for f in last_fills)
            if u_bought:
                low = max(low, p + 1)
            else:
                high = min(high, p)
        elif last_q["bid_size"] == 1 and last_q["bid"] != 0:
            p = last_q["bid"]
            u_sold = any(f["bot_id"] == self.U and f["side"] == "bid" for f in last_fills)
            if u_sold:
                high = min(high, p - 1)
            else:
                low = max(low, p)

        self.theta_range = [low, high]

        rounds_left = 11 - r
        if low == high or rounds_left == 1:
            self.harvested = True
            if self.V == 5:
                if low > 5:
                    return {"bid": 0, "ask": low - 1, "bid_size": 1, "ask_size": max(1, self.U_rem)}
                elif high < 5:
                    return {"bid": high + 1, "ask": 40, "bid_size": max(1, self.U_rem), "ask_size": 1}
                else:
                    return {"bid": 0, "ask": 40, "bid_size": 1, "ask_size": 1}
            else: # V == 35
                if high < 35:
                    return {"bid": high + 1, "ask": 40, "bid_size": max(1, self.U_rem), "ask_size": 1}
                elif low > 35:
                    return {"bid": 0, "ask": low - 1, "bid_size": 1, "ask_size": max(1, self.U_rem)}
                else:
                    return {"bid": 0, "ask": 40, "bid_size": 1, "ask_size": 1}

        # Probing:
        if self.V == 5:
            if low >= 5:
                mid = (low + high) // 2
                return {"bid": 0, "ask": mid, "bid_size": 1, "ask_size": 1}
            else:
                mid = (low + high + 1) // 2
                return {"bid": mid, "ask": 40, "bid_size": 1, "ask_size": 1}
        else: # V == 35
            if high <= 35:
                mid = (low + high + 1) // 2
                return {"bid": mid, "ask": 40, "bid_size": 1, "ask_size": 1}
            else:
                mid = (low + high) // 2
                return {"bid": 0, "ask": mid, "bid_size": 1, "ask_size": 1}


_strategy = Strategy()

def quote(observation):
    return _strategy.quote(observation)
