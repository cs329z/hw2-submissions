"""Two reference policies. Both operate exclusively on public observations."""
import json
from pathlib import Path


def order(bid=0, ask=40, bid_size=1, ask_size=1):
    return dict(bid=bid, ask=ask, bid_size=bid_size, ask_size=ask_size)


class Policy:
    def __init__(self):
        self.table = json.loads(Path(__file__).with_name("policy.json").read_text())
        self.stage = "idle"

    def idle(self):
        self.stage = "idle"
        return order()

    def start_posted(self, obs, fair, low, high, capacity):
        self.fair, self.low, self.high, self.capacity = fair, low, high, capacity
        return self.posted_order(obs)

    def posted_order(self, obs):
        if self.capacity == 0 or self.high <= 1:
            return self.idle()
        key = f'{obs["rounds_left"]},{self.low},{self.high},{self.capacity}'
        self.margin, size = self.table["posted"][key]
        self.stage = "posted"
        return (order(ask=5+self.margin, ask_size=size) if self.fair == 5
                else order(bid=35-self.margin, bid_size=size))

    def update_posted(self, obs):
        previous = obs["history"][-1]
        filled = previous["ask_filled" if self.fair == 5 else "bid_filled"]
        if filled:
            self.low = max(self.low, self.margin+1)
            self.capacity -= filled
        else:
            self.high = self.margin
        return self.posted_order(obs)

    def identify_corner(self):
        self.stage = "identify_corner"
        return order(bid=6, bid_size=40)

    def finish_corner(self, obs):
        filled = obs["history"][-1]["bid_filled"]
        if filled == 39:
            return self.idle()
        if filled != 40:
            raise ValueError("unexpected capacity observation")
        self.stage = "idle"
        return order(ask=34, ask_size=39)


class ReferenceTrader(Policy):
    """5/35 tail screen, asymmetric information probes, then posted pricing."""
    def quote(self, obs):
        if obs["round"] == 1:
            self.stage = "opening"
            return order(5,35)
        prev = obs["history"][-1]
        if self.stage == "opening":
            if prev["bid_filled"]:
                self.stage, self.price = "tail_buy", 1
                return order(bid=self.price, bid_size=39)
            if prev["ask_filled"]:
                self.stage, self.price = "tail_sell", 39
                return order(ask=self.price, ask_size=39)
            self.stage = "probe_low"
            return order(6,35)
        if self.stage == "tail_buy":
            if prev["bid_filled"]:
                return self.idle()
            self.price += 1
            return order(bid=self.price, bid_size=39)
        if self.stage == "tail_sell":
            if prev["ask_filled"]:
                return self.idle()
            self.price -= 1
            return order(ask=self.price, ask_size=39)
        if self.stage == "probe_low":
            if not prev["bid_filled"]:
                return self.start_posted(obs,35,0,29,40)
            self.stage = "probe_high"
            return order(ask=34)
        if self.stage == "probe_high":
            if not prev["ask_filled"]:
                return self.start_posted(obs,5,0,29,40)
            return self.identify_corner()
        if self.stage == "identify_corner":
            return self.finish_corner(obs)
        if self.stage == "posted":
            return self.update_posted(obs)
        return self.idle()


class AlternativeTrader(Policy):
    """A distinct feasible policy opening 6/34 with one lot on each side."""
    def both_order(self, obs):
        if self.low >= 5:
            return self.start_posted(obs,self.fair,self.low-5,self.high-5,40)
        key = f'{obs["rounds_left"]},{self.low},{self.high}'
        self.bid, self.ask, size = self.table["both"][key]
        if self.bid == 0 and self.ask == 40:
            return self.idle()
        self.stage = "both"
        return (order(self.bid,self.ask,40,size) if self.fair == 5
                else order(40-self.ask,40-self.bid,size,40))

    def quote(self, obs):
        if obs["round"] == 1:
            self.stage = "opening"
            return order(6,34)
        prev = obs["history"][-1]
        if self.stage == "opening":
            if prev["bid_filled"] and prev["ask_filled"]:
                self.stage, self.price = "tail_pair", 1
                return order(1,39,39,39)
            self.fair = 5 if prev["bid_filled"] else 35
            self.low, self.high = 0,34
            return self.both_order(obs)
        if self.stage == "tail_pair":
            if prev["bid_filled"] or prev["ask_filled"]:
                return self.idle()
            self.price += 1
            if self.price > 5:
                return self.identify_corner()
            return order(self.price,40-self.price,39,39)
        if self.stage == "both":
            low_fill = prev["bid_filled" if self.fair == 5 else "ask_filled"]
            high_fill = prev["ask_filled" if self.fair == 5 else "bid_filled"]
            if low_fill:
                return self.idle()
            if high_fill:
                return self.start_posted(obs,self.fair,max(self.low,self.ask+1)-5,
                                         self.high-5,40-high_fill)
            self.low, self.high = max(self.low,self.bid), min(self.high,self.ask)
            return self.both_order(obs)
        if self.stage == "identify_corner":
            return self.finish_corner(obs)
        if self.stage == "posted":
            return self.update_posted(obs)
        return self.idle()
