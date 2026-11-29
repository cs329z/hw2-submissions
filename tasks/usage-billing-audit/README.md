# usage-billing-audit

A guide for anyone reviewing this task. The one page summary is in `report.pdf`.

## The idea

A company bills its customers with an old program called `legacy-billing`. It is a compiled binary with no source code and no written rules. A contractor started rewriting it in Python, and the rewrite got October's invoices wrong. The agent has to fix the Python version so it produces exactly the same invoices as the old program, for any data and any month.

Nobody tells the agent the billing rules. It has to discover them by running the old program on data it writes itself and comparing the results. I built it this way because that is what real legacy migrations look like.

## Where things are

| Path | What it is |
|---|---|
| `instruction.md` | The prompt the agent sees |
| `environment/app/` | Everything the agent starts with in `/app` |
| `environment/app/billing/` | The contractor's Python port, which has the bugs |
| `environment/app/data/` | Sample data for September to November 2026 |
| `environment/app/DATA_FORMAT.md` | What each data field means (not how billing works) |
| `environment/app/SUPPORT_TICKETS.md` | Three customer complaints that point at a few of the bugs |
| `environment/legacy/legacy_billing.py` | Source for the old program. The Dockerfile compiles it into the `legacy-billing` binary, and only the binary ends up in the agent's container |
| `solution/billing/` | My correct implementation, which is also what the binary is compiled from |
| `solution/solve.sh` | The oracle. It copies `solution/billing/` over the port and regenerates October |
| `tests/test_outputs.py` | The verifier |
| `tests/reference/` | A copy of `solution/billing/` the verifier uses to compute the right answers |
| `tests/data/` | The sample data plus two hidden datasets the agent never sees |
| `tests/generate_data.py` | The seeded script that made every dataset |
| `artifacts/` | The oracle run and the five Gemini runs |

## What the port gets wrong

The starter port disagrees with the old program on nine rules. It counts retried events twice, ignores time zones when deciding which month an event belongs to, prices API calls with the wrong kind of tiers, uses a customer's current plan instead of the plan they had at the end of the month, puts corrections in the wrong month, rounds with floats, ignores tax exemptions, bills sub accounts separately instead of on the parent's invoice, and ignores credits entirely.

## How grading works

`tests/test.sh` first deletes the `legacy-billing` binary so the agent's code cannot lean on it. Then `tests/test_outputs.py` copies only the `.py` files from `/app/billing`, runs them on seven dataset and month combinations, and compares every invoice to the reference down to the cent. It also checks the October file the agent regenerates. That makes 8 checks, and the reward is 1 only if all 8 pass.

The two hidden datasets use different prices and include cases the sample data never shows. These are a plan change at exactly midnight on the 1st, a credit that expires exactly at the end of a month, retried events that arrive with a later timestamp in the next month, corrections larger than the usage, and a quiet January 2027. The instruction tells the agent that the hidden data has cases it has not seen.

## How I checked the verifier

The oracle scores 1 and the untouched starter scores 0. A port that secretly copies and calls the legacy binary also scores 0. I planted 18 different single bugs in the reference one at a time, and every one of them is caught by at least one check.

## The five Gemini runs

| Attempt | Folder in `artifacts/usage-billing-audit-gemini/` | Reward | Checks passed |
|---|---|---|---|
| 1 | `usage-billing-audit__yPADnD7` | 1 | 8 of 8 |
| 2 | `usage-billing-audit__tX7P26j` | 0 | 6 of 8 |
| 3 | `usage-billing-audit__F6LQmYv` | 0 | 4 of 8 |
| 4 | `usage-billing-audit__NYemBLW` | 0 | 6 of 8 |
| 5 | `usage-billing-audit__TfxDsme` | 1 | 8 of 8 |

Each run folder has the full trajectory in `agent/` and the verifier output in `verifier/test-stdout.txt`, which lists every invoice that did not match.

## Running it yourself

Run these from the repository root.

```bash
# oracle (should score 1)
uv run harbor run --path tasks/usage-billing-audit --agent oracle \
  --n-attempts 1 --n-concurrent 1 --job-name check-oracle --jobs-dir /tmp/jobs --yes

# one agent attempt
uv run harbor run --path tasks/usage-billing-audit \
  --agent-import-path pinned_agent:MiniSweAgent \
  --model openrouter/google/gemini-3.8-flash --env-file .env \
  --n-attempts 1 --n-concurrent 1 --job-name check-agent --jobs-dir /tmp/jobs --yes
```
