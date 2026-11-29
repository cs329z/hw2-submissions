# Packing-min-square-final

This task keeps the original twelve-part packing problem, 219.3 mm baseline, 214.5 mm full-credit target and 0.1 mm clearance rule. The agent has 30 minutes instead of 20. The prompt asks it to create a valid submission early, preserve verified improvements, keep experiments separate, and reserve time for completion.

The public environment and frozen verifier rules are unchanged. The private oracle uses the successful prototype's no-fit-polygon search, which produced a 212.3003 mm layout. The source scripts and original winning plan are preserved in `solution/`. They are excluded from the agent's image.

The earlier five formal attempts and prototype runs belong to their original task versions. They are not copied or relabeled as results for this new task. Five fresh Gemini attempts have now completed under `artifacts/packing-min-square-final-gemini/`, run sequentially with no automatic retries. All five submitted valid improvements and finished without exceptions. One earned full credit. Rewards in attempt order are 0.231121, 1.000000, 0.230702, 0.208544 and 0.191283, with mean 0.372330. `batch-summary.json` records the final metrics, durations and provider-reported costs.

The first attempt was interrupted by host sleep, so its wall-clock duration includes a substantial inactive gap. See `freshness-and-timing-audit.json` in the batch directory. The other four agent execution durations were about 9.5, 16.1, 10.7 and 14.6 minutes. No live countdown was added during this batch. The frozen task contract still matches. `report.tex` and the one-page `report.pdf` describe these five results, the approaches used, and the evaluation limits. `cs329z.sty` is included so the source can be compiled with the provided template style.

The fresh Harbor oracle check completed successfully with no exception. The independent verifier confirmed all twelve parts, a 212.3003 mm square, 0.1001 mm minimum clearance, and reward 1.0. Its logs are under `artifacts/packing-min-square-final-oracle/packing-min-square-final__MjskWXi/`.

A separate fresh no-op check is saved under `artifacts/packing-min-square-final-nop/packing-min-square-final__9vfMYHh/`. It completed without a harness exception and received reward 0.0 because no `plan.json` was submitted. This tests doing nothing. The valid but unimproved baseline also scores 0 under the frozen scoring rules. Neither this check nor the oracle counts toward the five model attempts.

To validate the oracle from the repository root, run

```bash
uv run harbor run -p tasks/packing-min-square-final --agent oracle --job-name packing-min-square-final-oracle --jobs-dir tasks/packing-min-square-final/artifacts --n-concurrent 1 --max-retries 0 --yes
```

`contract.json` records hashes of the prompt, metadata, public environment, private solution and verifier before evaluation. Reports and run artifacts are excluded.
