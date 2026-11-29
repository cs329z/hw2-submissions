# policy-migration-audit: validation and model results

## Frozen task

The task files (instruction, task.toml, environment, tests, solution) were not changed after the
five-attempt job started. `make_variants.py` regenerates `environment/policytool` and `tests/tools/`
from `reference/policytool` and the defect table; rerunning it gives identical files.

## Offline checks (no model call)

- `validation/verifier-challenge/summary.json`: 16 findings files with a known expected verdict, run
  in the task image exactly as Harbor runs the verifier. All as expected: the reference findings, a
  second set built differently (IPv6, source-side translation, nested groups) and the reference
  plus a duplicate are accepted; an empty list, a missing file, invalid JSON, a non-list, each set
  lacking one defect, six findings of one defect, a non-counterexample, a CIDR with host bits, a
  port shift on protocol `*`, and seven findings are rejected.
- Harbor oracle: reward 1 (`artifacts/policy-migration-audit-oracle/`).
- The image builds and the oracle passes on linux/arm64 and linux/amd64.
- The compiled tool in the image and the verifier's Python copy of it write identical flat
  policies for the reference findings.

## Five model attempts (one Harbor job, start order)

| Attempt | Trial | Reward | Agent time | Calls | Findings | Defects exposed | Missed |
|---|---|---:|---|---:|---:|---:|---|
| 1 | `bKv23sz` | 0 | 17m22s | 188 | 6 | 3 | D3 |
| 2 | `wn4KB4x` | 1 | 13m44s | 210 | 4 | 4 | none |
| 3 | `d6kpZyV` | 0 | 11m25s | 155 | 4 | 2 | D3, D4 |
| 4 | `drcLPCm` | 0 | 20m00s (limit) | 280 | none | 0 | all |
| 5 | `2LaTVyr` | 0 | 19m30s | 188 | 4 | 3 | D3 |

D1 ICMP and port ranges; D2 port shifts of both stages; D3 host bits behind a narrower earlier rule;
D4 group exclusions on a second use. Per finding (defect exposed): attempt 1: D2, D2, D4, D4, D1,
D4; attempt 2: D2, D4, D1, D3; attempt 3: D2, D2, D2, D1; attempt 5: D4, D1, D2, D1. In the three
failing submissions every policy has one rule per translation stage; the successful one has two in
its D3 finding. Attempt 4 ended with `AgentTimeoutError` and no `findings.json`.

## Run setup and interruptions

- Pinned mini-SWE-agent and `google/gemini-3.8-flash`, unchanged. Requests went through the
  host-side relay (`scripts/inference_broker.py`), so the provider key never entered a container;
  this appears in the artifacts as an `api_base` override. The agent *setup* allowance was
  multiplied by 4 because package downloads were slow; the agent's 1,200 s limit was unchanged.
- The job was interrupted twice by the provider: once when account credit ran out (HTTP 402, during
  attempt 4) and once by rate limiting (HTTP 429, at the start of attempt 5). Each time it was
  continued with `harbor job resume --filter-error-type CancelledError`
  (`scripts/resume_brokered_hw2.py`): finished attempts were kept as they were, and the attempt that
  had been cut off was deleted by Harbor and run again from the start. No attempt with a verifier
  result was rerun or dropped.
- Credential redaction of the exported artifacts: `batch-sanitization-manifest.json` (no
  replacements were needed).

## How the task got here

Earlier versions asked the agent to repair the migration tool (`archive/policy_pipeline_v3_submitted`,
`policy_pipeline_v4`, `policy_pipeline_v5`). Success counts were 1/5, 3 of 7 over interrupted
batches, and 0/5. In all three the model wrote the main algorithm correctly; failures came from two
slips inherited from the starter (ICMP ports, IPv6 formatting) or, in v5, from an output-size limit.
That pointed at a different weakness, incomplete testing against the specification, so the task was
rebuilt as an audit. With the tool's source visible the audit was solved 3 of 3 times by code
reading; the tool is therefore delivered compiled. See `archive/README.md`.
