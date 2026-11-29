from trader_assets.policy import ReferenceTrader
policy=ReferenceTrader()
burned=False
def quote(obs):
 global burned
 action=policy.quote(obs)
 if not burned and getattr(policy,'fair',None)==5 and action==dict(bid=0,ask=40,bid_size=1,ask_size=1):
  burned=True
  return dict(bid=6,ask=40,bid_size=3,ask_size=1)
 return action
