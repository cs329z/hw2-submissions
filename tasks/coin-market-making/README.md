# Coin market-making arcade

Build a trading policy that discovers what two counterparties know and want,
then converts those observations into settlement profit. The agent develops
`trader.py` using a practice exchange and submits a reusable policy. It must
manage the tradeoff between information gathering, price discovery, remaining
counterparty volume, and ten available decisions.

**Pass threshold: mean PnL at least 587 across all 164 equally likely cases.** The agent is told to maximize expected PnL and that reward 1 requires a mean within a small margin of a strong reference policy; the number 587 is not disclosed in `instruction.md` or by `play.py`. The true optimum is at least the oracle's 587.43 and at most about 588.98 (V revealed for free), so the bar is within 0.34% of optimal.
Every quote must be legal and satisfy the stated runtime limits. Positive-PnL
counts are reported, not separately graded. The original arcade's unspecified
weighted score is replaced by this explicit objective.

## Rules made explicit

The task retains the two counterparties and ten-decision shared-quote setup:

* `V` is 5 or 35 with equal probability.
* `theta` is uniform on the 41 integers from 0 to 40, independent of `V`.
* One bot knows `V` and can trade 60 lots; the other uses `theta` and can trade
  40 lots. Each bot's per-order limit equals its total game limit. IDs `A` and
  `B` are assigned independently and uniformly.
* Quotes have integer prices from 0 to 40, `bid < ask`, and integer sizes
  1–100 on both sides. All bots see the same quote.
* Bots trade only at strictly favorable prices. Buying and selling consume
  cumulative gross volume, never net inventory capacity.
* Same-side demand splits the displayed size equally; `A` gets the odd lot.
  Unused shares caused by a cap are redistributed to unmet demand, `A` first.
* A fresh quote replaces the previous one each round. There are no fees,
  position limits, actual sleeps, or trades between the ten responses.

The instruction specifies these choices, including tie allocation, before the
agent starts. Both quote sides are mandatory; 0/40 is a legal inactive quote.
Observations include individual fill IDs and aggregate fills, cash, position,
and the complete public history. They never include hidden values or bot types.

## What is tested

An agent can inspect the public simulator, design probing quotes, run practice
games, inspect failed cases, and revise its policy. A static spread or a single
profitable-looking trade does not establish success. The final policy is run
over the full distribution, so unlucky sampling cannot determine the reward.

The reference scores **587.4268292683**, with positive PnL in 152 of 164 cases.
A distinct strategy opening 6/34 scores **587.3414634146** and also passes.
These are feasible reference strategies, not certified global optima. For
comparison, knowing every hidden value in advance would allow at most
`40 * max(abs(theta - V) - 1, 0)` per case, averaging **590.2439024390**.

The reference begins with a 5/35 tail screen and asymmetric information probes.
It then uses finite-horizon dynamic programming for posted-price offers to the
uninformed bot. The table considers all useful integer order sizes and prices;
it optimizes these continuations, not the entire partially observed game.
Ambiguous endpoint cases use the different volume caps to identify which bot
is informed. The alternative starts with 6/34 and has a different continuation.
The agent does not receive either strategy or their policy tables initially.

## Files

| File | Purpose |
|---|---|
| `instruction.md` | Full agent-facing rules and API (objective: maximize expected PnL; pass rule stated, 587 not disclosed) |
| `task.toml` | Harbor task and resource limits |
| `environment/market.py` | Public practice exchange |
| `environment/play.py`, `worker.py` | Practice runner and observation-only adapter |
| `environment/trader.py` | Passive starter; scores zero |
| `solution/solve.sh` | Builds the reference submission |
| `solution/generate.cpp` | Generates the small continuation-policy table |
| `solution/policy.py`, `trader.py`, `alternative.py` | Two valid reference policies |
| `tests/test_outputs.py`, `test.sh` | Independent grading and reward output |
| `tests/market.py` | Pristine public simulator copied into each policy workspace |
| `validate.py` | Rule checks, exhaustive references, and failing submissions |
| `validation/results.json` | Actual local validation summary |

Only `environment/` is copied into the agent's initial container. The submitted
files are `trader.py` and optional `trader_assets/`; other workspace files are
not included in policy evaluation. Any compliant implementation can pass.

## Verification and isolation

The trusted verifier implements allocation and settlement independently of
`market.py`. It snapshots the submitted files, then starts a new policy process
and private workspace for each of the 164 cases in shuffled order. Only public
JSON observations cross into that process. Hidden values are neither process
arguments nor environment variables. Settlement is computed by the parent.

In Docker, the verifier runs as root, makes `/tests`, `/solution`, and its logs
private, and executes each policy under a fresh unprivileged OS identity.
It never imports submitted code into the process holding hidden values.
The policy cannot change the grader by editing the public practice helpers.
`play.py` uses the same snapshot rule: each practice game runs from a fresh
workspace holding `trader.py`, `trader_assets/`, and the public `market.py`.
Policies may `import market`; the grader supplies its own pristine copy
(`tests/market.py`, byte-identical to `environment/market.py`), so edits to
`/app/market.py` never affect grading. Other `/app` files are not importable.
Local validation exercises the same protocol and trusted rules, but does not
exercise Docker's OS-user separation.

The verifier writes `reward.txt` and `results.json`, including all game
histories, actual PnLs, failure details, and runtime. A missing submission,
exception, malformed quote, timeout, or score below 587 receives reward 0.
Unexpected verifier failures are marked `verifier_error`, not ordinary model
failures. There is no check requiring a particular opening or algorithm.

Agent development time is 900 seconds. Policy execution is limited to 1 second
per call, 5 seconds per game, 120 seconds across the suite, and 512 MiB of
address space. Precomputed assets are allowed. The verifier's outer timeout is
300 seconds. These are execution limits, not twenty seconds of real-time
waiting for each simulated game.

## Local validation

From the assignment repository root:

```bash
uv run python tasks/coin-market-making/validate.py
```

This builds the references and checks:

* Strict positive-edge trading, cash/position signs, odd-lot allocation,
  redistribution when capped, gross-volume depletion, and the ten-round limit.
* Public/trusted simulator agreement on 5,000 independently generated rounds.
* Both reference policies through the actual verifier CLI on all 164 cases.
* Missing, malformed, crashing, noisy, slow, and late-invalid submissions.
* A passive policy that scores zero and a legal near-miss that would pass 585
  but fails the requested 587 threshold.

To inspect a practice trajectory after validation:

```bash
uv run python tasks/coin-market-making/environment/play.py \
  --trader tasks/coin-market-making/validation/reference/trader.py \
  --exhaustive --output /tmp/coin-practice.json
```

## Harbor and Gemini runs

First run the oracle to validate the actual Docker environment:

```bash
uv run harbor run \
  --path tasks/coin-market-making \
  --agent oracle \
  --n-attempts 1 --n-concurrent 1 \
  --job-name coin-market-making-oracle \
  --jobs-dir tasks/coin-market-making/artifacts \
  --yes
```

Then run the five Gemini attempts together (the submitted run,
`artifacts/coin-market-making-gemini/`, used these settings):

```bash
uv run harbor run \
  --path tasks/coin-market-making \
  --agent-import-path pinned_agent:MiniSweAgent \
  --model openrouter/google/gemini-3.8-flash \
  --env-file .env \
  --n-attempts 5 --n-concurrent 5 \
  --agent-setup-timeout-multiplier 3 \
  --job-name coin-market-making-gemini \
  --jobs-dir tasks/coin-market-making/artifacts \
  --yes
```

The longer setup timeout is needed only because five concurrent agent installs
can exceed Harbor's default; the 900 s agent budget is unchanged. Use
`writeup/4_create_tasks/report.tex` to produce the required task report.
