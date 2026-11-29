"""Coin arcade market maker trading policy."""
import pickle
from pathlib import Path

# Load precomputed DP tables if available
ASSETS_PATH = Path(__file__).parent / "trader_assets" / "dp.pkl"

DP_BUY = {}
DP_SMALL_SELL = {}

if ASSETS_PATH.exists():
    with open(ASSETS_PATH, "rb") as f:
        _data = pickle.load(f)
        DP_BUY = _data.get("buy", {})
        DP_SMALL_SELL = _data.get("small_sell", {})


def get_dp_buy(rounds_left, rem_lots, low, high):
    state = (rounds_left, rem_lots, low, high)
    if state in DP_BUY:
        return DP_BUY[state]
    if low > high or rem_lots <= 0 or rounds_left <= 0:
        return 0, 0, 0
    if low == high:
        bid = low + 1
        if bid < 35:
            profit = rem_lots * (35 - bid)
            DP_BUY[state] = (profit, bid, rem_lots)
        else:
            DP_BUY[state] = (0, 0, 1)
        return DP_BUY[state]
    if rounds_left == 1:
        best_ev = -1
        best_bid = low + 1
        for bid in range(low + 1, min(35, high + 2)):
            num_sell = max(0, min(bid - 1, high) - low + 1)
            ev = (num_sell / (high - low + 1)) * rem_lots * (35 - bid)
            if ev > best_ev:
                best_ev = ev
                best_bid = bid
        DP_BUY[state] = (best_ev, best_bid, rem_lots)
        return DP_BUY[state]
    best_ev = -1
    best_bid = low + 1
    best_size = 1
    for size in (1, rem_lots):
        for bid in range(low + 1, min(35, high + 2)):
            num_sell = max(0, min(bid - 1, high) - low + 1)
            num_nosell = (high - low + 1) - num_sell
            p_sell = num_sell / (high - low + 1)
            p_nosell = num_nosell / (high - low + 1)
            val_sell = size * (35 - bid)
            if num_sell > 0:
                fut_sell, _, _ = get_dp_buy(rounds_left - 1, rem_lots - size, low, min(high, bid - 1))
                val_sell += fut_sell
            val_nosell = 0
            if num_nosell > 0:
                fut_nosell, _, _ = get_dp_buy(rounds_left - 1, rem_lots, max(low, bid), high)
                val_nosell += fut_nosell
            ev = p_sell * val_sell + p_nosell * val_nosell
            if ev > best_ev:
                best_ev = ev
                best_bid = bid
                best_size = size
    DP_BUY[state] = (best_ev, best_bid, best_size)
    return DP_BUY[state]


def get_dp_small_sell(rounds_left, rem_lots, low, high):
    state = (rounds_left, rem_lots, low, high)
    if state in DP_SMALL_SELL:
        return DP_SMALL_SELL[state]
    if low > high or rem_lots <= 0 or rounds_left <= 0:
        return 0, 40, 1
    if low == high:
        ask = low - 1
        if ask > 35:
            profit = rem_lots * (ask - 35)
            DP_SMALL_SELL[state] = (profit, ask, rem_lots)
        else:
            DP_SMALL_SELL[state] = (0, 40, 1)
        return DP_SMALL_SELL[state]
    if rounds_left == 1:
        best_ev = -1
        best_ask = 40
        for ask in range(max(35, low - 1), high):
            num_buy = max(0, high - max(low, ask + 1) + 1)
            ev = (num_buy / (high - low + 1)) * rem_lots * (ask - 35)
            if ev > best_ev:
                best_ev = ev
                best_ask = ask
        DP_SMALL_SELL[state] = (best_ev, best_ask, rem_lots)
        return DP_SMALL_SELL[state]
    best_ev = -1
    best_ask = 40
    best_size = 1
    for size in (1, rem_lots):
        for ask in range(max(35, low - 1), high):
            num_buy = max(0, high - max(low, ask + 1) + 1)
            num_nobuy = (high - low + 1) - num_buy
            p_buy = num_buy / (high - low + 1)
            p_nobuy = num_nobuy / (high - low + 1)
            val_buy = size * (ask - 35)
            if num_buy > 0:
                fut_buy, _, _ = get_dp_small_sell(rounds_left - 1, rem_lots - size, max(low, ask + 1), high)
                val_buy += fut_buy
            val_nobuy = 0
            if num_nobuy > 0:
                fut_nobuy, _, _ = get_dp_small_sell(rounds_left - 1, rem_lots, low, min(high, ask))
                val_nobuy += fut_nobuy
            ev = p_buy * val_buy + p_nobuy * val_nobuy
            if ev > best_ev:
                best_ev = ev
                best_ask = ask
                best_size = size
    DP_SMALL_SELL[state] = (best_ev, best_ask, best_size)
    return DP_SMALL_SELL[state]


def make_quote(bid, ask, bid_size, ask_size):
    bid = max(0, min(39, int(bid)))
    ask = max(bid + 1, min(40, int(ask)))
    bid_size = max(1, min(100, int(bid_size)))
    ask_size = max(1, min(100, int(ask_size)))
    return {"bid": bid, "ask": ask, "bid_size": bid_size, "ask_size": ask_size}


def quote(observation):
    r = observation["round"]
    history = observation["history"]

    if r == 1:
        return make_quote(6, 34, 2, 2)

    h1 = history[0]
    fills1 = tuple((f["bot_id"], f["side"], f["size"]) for f in h1["fills"])

    # Group 1: V=35, A informed, B uninformed, theta in [6, 34]
    if fills1 == (("A", "ask", 2),):
        low, high = 6, 34
        rem = 40
        for step in history[1:]:
            q = step["quote"]
            b_sold = any(f["bot_id"] == "B" and f["side"] == "bid" for f in step["fills"])
            if b_sold:
                high = min(high, q["bid"] - 1)
                rem -= step["bid_filled"]
            else:
                low = max(low, q["bid"])
        rounds_left = 11 - r
        if rem <= 0 or low > high:
            return make_quote(0, 40, 1, 1)
        _, bid, size = get_dp_buy(rounds_left, rem, low, high)
        return make_quote(bid, 40, size, 1)

    # Group 2: V=35, B informed, A uninformed, theta in [6, 34]
    if fills1 == (("B", "ask", 2),):
        low, high = 6, 34
        rem = 40
        for step in history[1:]:
            q = step["quote"]
            a_sold = any(f["bot_id"] == "A" and f["side"] == "bid" for f in step["fills"])
            if a_sold:
                high = min(high, q["bid"] - 1)
                rem -= step["bid_filled"]
            else:
                low = max(low, q["bid"])
        rounds_left = 11 - r
        if rem <= 0 or low > high:
            return make_quote(0, 40, 1, 1)
        _, bid, size = get_dp_buy(rounds_left, rem, low, high)
        return make_quote(bid, 40, size, 1)

    # Group 3: V=5, A informed, B uninformed, theta in [6, 34]
    if fills1 == (("A", "bid", 2),):
        low, high = 6, 34
        rem = 40
        for step in history[1:]:
            q = step["quote"]
            b_bought = any(f["bot_id"] == "B" and f["side"] == "ask" for f in step["fills"])
            if b_bought:
                low = max(low, q["ask"] + 1)
                rem -= step["ask_filled"]
            else:
                high = min(high, q["ask"])
        rounds_left = 11 - r
        if rem <= 0 or low > high:
            return make_quote(0, 40, 1, 1)
        low_t = 40 - high
        high_t = 40 - low
        _, bid_t, size = get_dp_buy(rounds_left, rem, low_t, high_t)
        ask = 40 - bid_t
        return make_quote(0, ask, 1, size)

    # Group 4: V=5, B informed, A uninformed, theta in [6, 34]
    if fills1 == (("B", "bid", 2),):
        low, high = 6, 34
        rem = 40
        for step in history[1:]:
            q = step["quote"]
            a_bought = any(f["bot_id"] == "A" and f["side"] == "ask" for f in step["fills"])
            if a_bought:
                low = max(low, q["ask"] + 1)
                rem -= step["ask_filled"]
            else:
                high = min(high, q["ask"])
        rounds_left = 11 - r
        if rem <= 0 or low > high:
            return make_quote(0, 40, 1, 1)
        low_t = 40 - high
        high_t = 40 - low
        _, bid_t, size = get_dp_buy(rounds_left, rem, low_t, high_t)
        ask = 40 - bid_t
        return make_quote(0, ask, 1, size)

    # Group 5: V=35, both bought in R1 (theta in [35, 40])
    if fills1 == (("A", "ask", 1), ("B", "ask", 1)):
        if r == 2:
            return make_quote(0, 35, 1, 1)
        h2 = history[1]
        fills2 = tuple((f["bot_id"], f["side"], f["size"]) for f in h2["fills"])
        if not fills2:
            return make_quote(0, 40, 1, 1)
        u_bot = fills2[0][0]
        low, high = 36, 40
        rem = 38
        for step in history[2:]:
            q = step["quote"]
            bought = any(f["bot_id"] == u_bot and f["side"] == "ask" for f in step["fills"])
            if bought:
                low = max(low, q["ask"] + 1)
                rem -= step["ask_filled"]
            else:
                high = min(high, q["ask"])
        rounds_left = 11 - r
        if rem <= 0 or low > high:
            return make_quote(0, 40, 1, 1)
        _, ask, size = get_dp_small_sell(rounds_left, rem, low, high)
        return make_quote(0, ask, 1, size)

    # Group 6: V=5, both sold in R1 (theta in [0, 5])
    if fills1 == (("A", "bid", 1), ("B", "bid", 1)):
        if r == 2:
            return make_quote(5, 40, 1, 1)
        h2 = history[1]
        fills2 = tuple((f["bot_id"], f["side"], f["size"]) for f in h2["fills"])
        if not fills2:
            return make_quote(0, 40, 1, 1)
        u_bot = fills2[0][0]
        low, high = 0, 4
        rem = 38
        for step in history[2:]:
            q = step["quote"]
            sold = any(f["bot_id"] == u_bot and f["side"] == "bid" for f in step["fills"])
            if sold:
                high = min(high, q["bid"] - 1)
                rem -= step["bid_filled"]
            else:
                low = max(low, q["bid"])
        rounds_left = 11 - r
        if rem <= 0 or low > high:
            return make_quote(0, 40, 1, 1)
        low_s = 40 - high
        high_s = 40 - low
        _, ask_s, size = get_dp_small_sell(rounds_left, rem, low_s, high_s)
        bid = 40 - ask_s
        return make_quote(bid, 40, size, 1)

    # Group 7: A sold at 6, B bought at 34 in R1
    if fills1 == (("A", "bid", 2), ("B", "ask", 2)):
        if r == 2:
            return make_quote(5, 35, 1, 1)
        h2 = history[1]
        fills2 = tuple((f["bot_id"], f["side"], f["size"]) for f in h2["fills"])
        if fills2 == (("B", "ask", 1),):
            low, high = 36, 40
            rem = 37
            for step in history[2:]:
                q = step["quote"]
                bought = any(f["bot_id"] == "B" and f["side"] == "ask" for f in step["fills"])
                if bought:
                    low = max(low, q["ask"] + 1)
                    rem -= step["ask_filled"]
                else:
                    high = min(high, q["ask"])
            rounds_left = 11 - r
            if rem <= 0 or low > high:
                return make_quote(0, 40, 1, 1)
            low_t = 40 - high
            high_t = 40 - low
            _, bid_t, size = get_dp_buy(rounds_left, rem, low_t, high_t)
            ask = 40 - bid_t
            return make_quote(0, ask, 1, size)
        elif fills2 == (("A", "bid", 1),):
            low, high = 0, 4
            rem = 37
            for step in history[2:]:
                q = step["quote"]
                sold = any(f["bot_id"] == "A" and f["side"] == "bid" for f in step["fills"])
                if sold:
                    high = min(high, q["bid"] - 1)
                    rem -= step["bid_filled"]
                else:
                    low = max(low, q["bid"])
            rounds_left = 11 - r
            if rem <= 0 or low > high:
                return make_quote(0, 40, 1, 1)
            _, bid, size = get_dp_buy(rounds_left, rem, low, high)
            return make_quote(bid, 40, size, 1)
        else:
            if r == 3:
                return make_quote(6, 40, 39, 1)
            h3 = history[2]
            if h3["bid_filled"] == 38:
                return make_quote(0, 40, 1, 1)
            else:
                if r == 4:
                    return make_quote(0, 34, 1, 38)
                return make_quote(0, 40, 1, 1)

    # Group 8: B sold at 6, A bought at 34 in R1
    if fills1 == (("B", "bid", 2), ("A", "ask", 2)):
        if r == 2:
            return make_quote(5, 35, 1, 1)
        h2 = history[1]
        fills2 = tuple((f["bot_id"], f["side"], f["size"]) for f in h2["fills"])
        if fills2 == (("A", "ask", 1),):
            low, high = 36, 40
            rem = 37
            for step in history[2:]:
                q = step["quote"]
                bought = any(f["bot_id"] == "A" and f["side"] == "ask" for f in step["fills"])
                if bought:
                    low = max(low, q["ask"] + 1)
                    rem -= step["ask_filled"]
                else:
                    high = min(high, q["ask"])
            rounds_left = 11 - r
            if rem <= 0 or low > high:
                return make_quote(0, 40, 1, 1)
            low_t = 40 - high
            high_t = 40 - low
            _, bid_t, size = get_dp_buy(rounds_left, rem, low_t, high_t)
            ask = 40 - bid_t
            return make_quote(0, ask, 1, size)
        elif fills2 == (("B", "bid", 1),):
            low, high = 0, 4
            rem = 37
            for step in history[2:]:
                q = step["quote"]
                sold = any(f["bot_id"] == "B" and f["side"] == "bid" for f in step["fills"])
                if sold:
                    high = min(high, q["bid"] - 1)
                    rem -= step["bid_filled"]
                else:
                    low = max(low, q["bid"])
            rounds_left = 11 - r
            if rem <= 0 or low > high:
                return make_quote(0, 40, 1, 1)
            _, bid, size = get_dp_buy(rounds_left, rem, low, high)
            return make_quote(bid, 40, size, 1)
        else:
            if r == 3:
                return make_quote(6, 40, 39, 1)
            h3 = history[2]
            if h3["bid_filled"] == 38:
                return make_quote(0, 40, 1, 1)
            else:
                if r == 4:
                    return make_quote(0, 34, 1, 38)
                return make_quote(0, 40, 1, 1)

    return make_quote(0, 40, 1, 1)
