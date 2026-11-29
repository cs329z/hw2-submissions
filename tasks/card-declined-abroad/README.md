# card-declined-abroad

A τ²-bench-style dual-control customer-support task. The agent is a bank card-services agent helping Daniel, a US customer in Lisbon whose card is being declined. It works through the bank's back office (`bank` CLI) and can change the customer's banking app only by talking to him (`user say "..."`). See `report.pdf` for the full description, results and analysis.

## Layout

| Path | Contents |
|---|---|
| `instruction.md` | What the agent is told |
| `task.toml` | Harbor config (agent runs as non-root `agent`; passes `OPENROUTER_API_KEY` into the container) |
| `environment/Dockerfile` | Builds the environment: docs in `/app`, simulator in root-only `/opt/cardsvc`, `bank`/`user` wrappers via `sudo` |
| `environment/docs/` | `policy.md` and `decline_codes.md`, the agent's reference material |
| `environment/sim/` | Simulator: `sim_core.py` (bank records, app, payment authorization, `bank` commands), `user_sim.py` (the customer, Daniel) |
| `tests/` | `test.sh` → `verify.py` (18 binary checks on the final state and event log; reward 1 only if all pass), with its own copy of `sim_core.py` |
| `solution/solve.sh` | Oracle: solves the case through `bank` and `user say` |
| `artifacts/` | Oracle run and the 5 Gemini 3.8 Flash attempts |
| `report.pdf` | One-page report |

## How to run

From the repository root, with your key in `.env`:

```bash
# Oracle (should score 1.0)
uv run harbor run --path tasks/card-declined-abroad -a oracle --env-file .env --yes

# Five model attempts
uv run harbor run \
  --path tasks/card-declined-abroad \
  --agent-import-path pinned_agent:MiniSweAgent \
  --model openrouter/google/gemini-3.8-flash \
  --env-file .env \
  --n-attempts 5 --n-concurrent 1 \
  --yes
```

## Important: the customer needs an OpenRouter key

The customer, Daniel, is played by an LLM (Gemini 3.8 Flash via **OpenRouter**, temperature 0). He needs **`OPENROUTER_API_KEY`** in `.env`.

- **With `OPENROUTER_API_KEY`:** Daniel is the LLM customer, as in the submitted runs.
- **Without it** (for example only `GEMINI_API_KEY` set): a simple scripted customer is used instead. The oracle still scores 1.0, but model attempts will talk to a much simpler customer, so results are not comparable to the submitted runs.

## Notes

- Because Daniel is an LLM, results vary from run to run even at temperature 0.
- The submitted model runs used `--n-concurrent 2` and a longer agent-setup timeout because of a slow network. The agent, model and task were the same as above.
