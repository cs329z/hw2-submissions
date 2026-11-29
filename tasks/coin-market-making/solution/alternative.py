from trader_assets.policy import AlternativeTrader

_policy = AlternativeTrader()


def quote(observation):
    return _policy.quote(observation)
