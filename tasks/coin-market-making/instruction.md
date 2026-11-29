# Build a trader for the Coin arcade game

You are building an automated market maker for a trading-training arcade.
Develop a policy that learns from order flow and prices a hidden-value
instrument. **Your goal is to maximize expected PnL** under the distribution
below.

It's better to have submitted a solution and iterate on it than not submitting
at all: whatever is in `/app/trader.py` when time runs out is what gets graded.
You only have **15 minutes**.

Write `/app/trader.py`, exposing `quote(observation) -> dict`. You may also create
files in `/app/trader_assets/`. The grader copies only these submission files
into a fresh workspace for each game, and `play.py` does the same. The original
public `market.py` is also placed there, so your policy may `import market`;
other files in `/app` are not importable. Python 3.12 and its standard library are
available at evaluation time; compiled Linux executables in `trader_assets/`
are also permitted. The development environment includes `g++`.

## The game

Each game lasts ten decision rounds, representing quote times 1, 3, ..., 19
seconds. This is simulated time: do not sleep. You post one shared bid and ask;
the bots respond once, on the following even second. They never quote, and you
cannot target an individual bot. Each new decision replaces both previous
quotes. Unfilled size does not execute again between decisions.

The settlement value `V` is 5 or 35 with equal probability. Independently,
`theta` is uniformly sampled from the **41 integers 0 through 40**. Both remain
fixed for the game. There are two persistent counterparty IDs, `A` and `B`:

* The **informed bot** values the instrument at `V`. Its maximum order size and
  maximum total traded volume per game are both 60 lots.
* The **uninformed bot** values the instrument at `theta`. Its maximum order
  size and maximum total traded volume per game are both 40 lots.

Which ID is informed is an independent fair coin. Bot types and private values
are hidden. A bot with value `x` sells to your bid exactly when `bid > x`, and
buys your ask exactly when `ask < x`. Equality produces no trade. Otherwise it
does nothing. Bots request as many eligible lots as their order limit and
remaining game-volume limit permit. Buying and selling both consume the same
cumulative-volume allowance; a later reversal does not replenish it.

## Quotes and fills

Return exactly these four fields, all integers (not floats or booleans):

```python
{"bid": 0, "ask": 40, "bid_size": 1, "ask_size": 1}
```

Prices satisfy `0 <= bid < ask <= 40`. Each size is from 1 through 100. The
minimum tick and minimum lot are both 1. Both sides must be present. Your cash
and net position have no limits. There are no fees.

For each side independently:

1. If one bot wants to trade, it receives the smaller of the displayed size
   and its remaining order/game allowance.
2. If both want to trade, initially offer half the displayed size to each,
   rounding down, capped by each bot's allowance. Allocate any remaining lots
   to `A` up to its unmet demand, then to `B` up to its unmet demand. This also
   reallocates capacity that the other bot could not use. For an odd size with
   neither bot capped, `A` gets the extra lot.

Fills consume displayed size. A `bid` fill means **you buy**: position increases
and cash decreases. An `ask` fill means **you sell**: position decreases and cash
increases. At the end, `PnL = cash + position * V`. Both cash and position start
at zero.

## Policy interface

`quote` receives a JSON-compatible dictionary such as:

```json
{
  "round": 1,
  "seconds": 1,
  "rounds_left": 10,
  "cash": 0,
  "position": 0,
  "history": []
}
```

On later calls, `history` contains all earlier rounds, in order:

```json
{
  "round": 1,
  "quote": {"bid": 10, "ask": 30, "bid_size": 2, "ask_size": 2},
  "bid_filled": 2,
  "ask_filled": 0,
  "fills": [{"bot_id": "A", "side": "bid", "price": 10, "size": 2}]
}
```

These are the only observations available during a game. In particular, no
settlement value, private value, bot type, grading-case index, or random seed is
provided. You can retain Python state across the ten calls within one game;
the process is restarted for the next game. Your program must operate using
the supplied observations and public rules. Do not inspect other processes,
verifier files, or data outside your submission workspace. Do not communicate
between games or access the network from the submitted policy.

Your submission must finish each call, including initial import on the first
call, within **1 second**, and each game within **5 seconds**. Across all 164
games, policy-process execution must take at most **120 seconds**. It has a 512 MiB
address-space limit. Precompute expensive data during development and save it
in `trader_assets/` if needed. Total submission size is at most 16 MiB and 1024 files. Symlinks
are not supported. Do not print to standard output; use standard error for
diagnostics. Exceptions, malformed quotes, protocol errors, or timeouts fail
the submission.

## Tools and evaluation

`market.py` implements a public simulator. `play.py` runs your submission in a
separate process, feeds it only observations, and reports performance:

```bash
python /app/play.py --trader /app/trader.py --exhaustive
python /app/play.py --trader /app/trader.py --games 100 --seed 329
python /app/play.py --trader /app/trader.py --exhaustive --output /app/practice.json
```

You may inspect these helpers and run as many practice games as development
time permits. Practice logs reveal settlement values after games so you can
diagnose mistakes. Grading uses an independent, trusted simulator; changing
the helpers does not change the grading rules.

The grader evaluates **all 164 equally likely cases**: two settlement values,
41 private values, and two assignments of bot IDs. It starts a fresh policy
process for each case. The order of cases carries no information. This measures
the distribution exactly, rather than estimating it from a lucky random sample.
Use a deterministic policy for reproducible results.

Every game must run legally. Your goal is to maximize expected PnL, which is
the mean PnL over these 164 cases. Reward is 1 if your mean PnL is within a
small margin of a strong reference policy, and 0 otherwise. Any strategy is
accepted; exact recovery of hidden values or a particular algorithm is not
required.
