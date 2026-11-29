# HTML-to-Markdown migration

Repair a buggy converter while preserving document content and structure. The oracle passed 49/49 cases. All five Gemini runs finished normally and received reward 0.

- `report.pdf`: task description and results.
- `artifacts/`: the oracle run and all five Gemini runs.
- `validation/`: optional checks supporting the results; not needed to run the task.

## Run

From the repository root, run `uv sync` and start Docker. These commands save new results separately from the submitted runs.

Oracle (no API key needed):

```sh
uv run harbor run \
  --path tasks/html-markdown-migration \
  --agent oracle --n-attempts 1 --n-concurrent 1 \
  --job-name html-markdown-migration-oracle-check \
  --jobs-dir development/rechecks --yes
```

Five Gemini attempts (requires `OPENROUTER_API_KEY` in `.env` and incurs API charges):

```sh
uv run harbor run \
  --path tasks/html-markdown-migration \
  --agent-import-path pinned_agent:MiniSweAgent \
  --model openrouter/google/gemini-3.8-flash \
  --env-file .env --n-attempts 5 --n-concurrent 1 \
  --job-name html-markdown-migration-gemini-check \
  --jobs-dir development/rechecks --yes
```

## Notes

I used a spending-limit proxy for the recorded runs, with the same model, prompts, tools, and generation settings. It routed requests to Google AI Studio or Vertex. The commands above use OpenRouter directly, so provider routing may differ and no proxy is needed. Use these commands instead of resuming saved configurations, which contain my local paths.

Report costs come from the provider charges in `validation/provider_costs.json`; Harbor's cost field is zero for the recorded runs.
