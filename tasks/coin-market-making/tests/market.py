"""Public practice simulator for Coin. The verifier has its own implementation."""
from copy import deepcopy


def validate_quote(quote):
    keys = {"bid", "ask", "bid_size", "ask_size"}
    if type(quote) is not dict or set(quote) != keys:
        raise ValueError("quote must contain exactly bid, ask, bid_size, ask_size")
    if any(type(quote[k]) is not int for k in keys):
        raise ValueError("all quote fields must be integers, not booleans")
    if not 0 <= quote["bid"] < quote["ask"] <= 40:
        raise ValueError("prices require 0 <= bid < ask <= 40")
    if not all(1 <= quote[k] <= 100 for k in ("bid_size", "ask_size")):
        raise ValueError("displayed sizes must be between 1 and 100")


class Game:
    def __init__(self, value, theta, informed_id):
        if value not in (5, 35) or type(theta) is not int or not 0 <= theta <= 40:
            raise ValueError("invalid hidden values")
        if informed_id not in ("A", "B"):
            raise ValueError("invalid informed ID")
        self.value, self.theta, self.informed_id = value, theta, informed_id
        self.valuations = {i: value if i == informed_id else theta for i in ("A", "B")}
        self.limits = {i: 60 if i == informed_id else 40 for i in ("A", "B")}
        self.volume = {i: 0 for i in ("A", "B")}
        self.cash = self.position = 0
        self.history = []

    def observation(self):
        if len(self.history) >= 10:
            raise ValueError("game is over")
        r = len(self.history) + 1
        return {"round": r, "seconds": 2 * r - 1, "rounds_left": 11 - r,
                "cash": self.cash, "position": self.position,
                "history": deepcopy(self.history)}

    def step(self, quote):
        validate_quote(quote)
        if len(self.history) >= 10:
            raise ValueError("game is over")
        record = {"round": len(self.history) + 1, "quote": dict(quote),
                  "bid_filled": 0, "ask_filled": 0, "fills": []}
        for side in ("bid", "ask"):
            price, size = quote[side], quote[side + "_size"]
            demand = {}
            for bot in ("A", "B"):
                interested = price > self.valuations[bot] if side == "bid" else price < self.valuations[bot]
                remaining = self.limits[bot] - self.volume[bot]
                if interested and remaining > 0:
                    demand[bot] = min(size, remaining, self.limits[bot])
            allocation = {bot: min(size // len(demand), qty)
                          for bot, qty in demand.items()}
            residual = size - sum(allocation.values())
            for bot in ("A", "B"):
                if bot in demand:
                    extra = min(residual, demand[bot] - allocation[bot])
                    allocation[bot] += extra
                    residual -= extra
            for bot in ("A", "B"):
                lots = allocation.get(bot, 0)
                if not lots:
                    continue
                self.volume[bot] += lots
                sign = 1 if side == "bid" else -1
                self.position += sign * lots
                self.cash -= sign * lots * price
                record[side + "_filled"] += lots
                record["fills"].append({"bot_id": bot, "side": side,
                                        "price": price, "size": lots})
        self.history.append(record)
        return deepcopy(record)

    def settle(self):
        return self.cash + self.position * self.value


def cases():
    return [(v, theta, bot) for v in (5, 35) for theta in range(41) for bot in ("A", "B")]
