from trader_assets.policy import ReferenceTrader

_policy = ReferenceTrader()


def quote(observation):
    return _policy.quote(observation)
