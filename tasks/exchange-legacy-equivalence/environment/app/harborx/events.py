"""Event constructors. An event of a given type always carries the same keys."""
from __future__ import annotations


def accepted(order_id):
    return {"type": "accepted", "id": order_id}


def rejected(order_id, reason):
    return {"type": "rejected", "id": order_id, "reason": reason}


def trade(symbol, price, qty, maker, taker, maker_fee, taker_fee):
    return {
        "type": "trade", "symbol": symbol, "price": price, "qty": qty,
        "maker": maker, "taker": taker, "maker_fee": maker_fee, "taker_fee": taker_fee,
    }


def auction_trade(symbol, price, qty, buy, sell, buy_fee, sell_fee):
    return {
        "type": "auction_trade", "symbol": symbol, "price": price, "qty": qty,
        "buy": buy, "sell": sell, "buy_fee": buy_fee, "sell_fee": sell_fee,
    }


def canceled(order_id, reason, remaining):
    return {"type": "canceled", "id": order_id, "reason": reason, "remaining": remaining}


def triggered(order_id):
    return {"type": "triggered", "id": order_id}


def amended(order_id, qty, price, priority):
    return {"type": "amended", "id": order_id, "qty": qty, "price": price, "priority": priority}


def phase(symbol, phase_name):
    return {"type": "phase", "symbol": symbol, "phase": phase_name}


def uncross(symbol, price, qty):
    return {"type": "uncross", "symbol": symbol, "price": price, "qty": qty}


def quote(symbol, bid, bid_qty, ask, ask_qty):
    return {"type": "quote", "symbol": symbol, "bid": bid, "bid_qty": bid_qty, "ask": ask, "ask_qty": ask_qty}


def indicative(symbol, price, qty):
    return {"type": "indicative", "symbol": symbol, "price": price, "qty": qty}


def book(symbol, phase_name, bids, asks, stops, last):
    return {"type": "book", "symbol": symbol, "phase": phase_name, "bids": bids, "asks": asks,
            "stops": stops, "last": last}


def account(owner, positions, cash, fees, volume, open_orders, open_buy, open_sell):
    return {"type": "account", "owner": owner, "positions": positions, "cash": cash, "fees": fees,
            "volume": volume, "open_orders": open_orders, "open_buy": open_buy, "open_sell": open_sell}


def stats(symbol, last, open_, high, low, volume, trades, vwap):
    return {"type": "stats", "symbol": symbol, "last": last, "open": open_, "high": high, "low": low,
            "volume": volume, "trades": trades, "vwap": vwap}
