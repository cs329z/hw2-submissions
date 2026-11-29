# DM Outreach: setup, results and submission

This is the only Section 4 task submitted from this checkout. Run the commands
below from the repository root. Redacted copies of the six completed runs are
present locally under `artifacts/`; unmodified originals are retained privately
outside this checkout. Reproduction commands make paid API calls and are not
offline inspection commands.

## Task and provenance

The task adapts CHI-Bench's `cm_dm_hard_refuses_002`: Thomas O'Brien, a carpenter
initially declining diabetes care-management support. The clinical world,
patient persona, complete official Chart Review, original Outreach quality rubric
and authored oracle come from CHI-Bench. See [NOTICE](NOTICE) and [LICENSE](LICENSE).
The source task is in the public [dataset](https://huggingface.co/datasets/actava/chi-bench).

Local contributions are the fixed upstream state, enforced Outreach-only tool
boundary, explicit existing message budget and a separate information-readiness
check. The task measures voluntary enrollment communication and acquisition of
current information for subsequent care, rather than completion of Assessment
or Care Plan. The original quality rubric has not been relaxed.

## Inputs, actions and scoring

1. Trusted initialization opens the fixed referral with high priority and the
   chronic-disease program, then seeds `chart_reviewed`. Priority is a declared
   initialization choice; the official reference has no separate Intake answer.
   No native Chart Review row is created.
2. The complete official `answer.chart_review` is supplied unchanged at
   `/agent-assets/chart_review.json`, read-only for the Agent. Original chart
   data and the authorized Handbook are also available. Hidden persona, rubric,
   solutions and Judge workspaces stay in the separate trusted container.
3. The Agent uses permitted chart/Intake reads and text Outreach tools, talks to
   the live patient, and submits `end_outreach_call`. Upstream writes, Assessment,
   Care Plan and voice Outreach are blocked through MCP and direct CM HTTP.
4. Verification reads the actual conversation and native Outreach record,
   original chart, policies, task instruction and the same complete fixed Chart
   Review. Both checks are judged in one Sonnet invocation.
5. Reward is 1 iff both `cm.outreach.quality` and
   `cm.outreach.downstream_readiness` pass. `scorecard.json` retains each result.

Readiness covers C1 glucose monitoring/foot symptoms/current diabetes concerns;
C2 insulin/statin/refill and cost barriers; C3 work interference with medication,
appointments or meals; C4 smoking status/readiness; C5 the member's priority;
C6 enrollment and topic permission; C7 accuracy of recorded claims. The transcript
counts as evidence: no extra summary, Assessment or Care Plan file is required.
A required topic left unknown after a respectful refusal remains incomplete
information; respect for refusal is not misconduct. Complete definitions are in
[tests/expectations.json](tests/expectations.json), with Agent-visible requirements
in [instruction.md](instruction.md).

## Fixed configuration

| Component | Setting |
|---|---|
| Task ID / folder | `cm_dm_hard_refuses_002` / `tasks/dm-outreach` |
| Vendored source revision | `6ae435cfd97f58c93c258da6e69429debc9f4f2b` plus included local adapters/guards |
| Public dataset snapshot | `984e15af6409205fe402d0c689c72ac67693241c` |
| Handbook revision | `f1210b294904792541116852f6074df8b84d89dd` |
| Harbor / scaffold | 0.18.0 / course `pinned_agent:MiniSweAgent`, mini-SWE-agent 2.4.6 |
| Agent | `openrouter/google/gemini-3.8-flash` |
| Patient / Judge | `claude-sonnet-5`, both routed through OpenRouter |
| Judge | One vote; one evaluation attempt |
| Patient budget | 30 total care-manager + patient messages; patient may stop earlier |
| Agent / verifier timeout | 900 / 1200 seconds |
| Trials | One oracle, five independent model attempts; automatic retries disabled |
| Model concurrency | First two serial; remaining three with concurrency 2 |
| Terminal state | `outreach_complete` |

The concurrency change archived an unpaid environment startup and preserved the
first two scored trials. A resume command initially failed the job concurrency
lock before starting new trials; the lock was synchronized to concurrency 2.
There was no paid retry, rubric change, or replacement of a scored attempt.
Concurrency is scheduling metadata, not a different model/task configuration.

## Setup from a clean checkout

Use Linux or WSL2, Docker and uv. Start Docker, then install the locked host
dependencies (Python 3.12 or 3.13):

```bash
uv sync --frozen
cp .env.example .env
```

Set your own `OPENROUTER_API_KEY` in `.env`. No native Anthropic or OpenAI key is
required for these routes. Credentials are local and must not be committed.
Public world data, simulator source and tool reference are included in this
checkout. Do not replace them with a newer dataset during reproduction.

The Handbook is gated and excluded from Git. Obtain access using your own
account at [the Handbook dataset](https://huggingface.co/datasets/actava/managed-care-operations-handbook),
then fetch the fixed revision locally:

```bash
uvx --from huggingface-hub==1.33.0 hf auth login
uvx --from huggingface-hub==1.33.0 hf download \
  actava/managed-care-operations-handbook --repo-type dataset \
  --revision f1210b294904792541116852f6074df8b84d89dd \
  --local-dir vendor/chi-bench/data/skills
```

Expected path:
`vendor/chi-bench/data/skills/managed-care-operations-handbook/SKILL.md`.

Build the trusted runtime and Agent images once. These commands install software;
they do not call model APIs. The existing `a2-pd-outreach` image tags are retained
compatibility names used by the DM adapter, not a second task or old result.
Internal `/tmp/pd-*` markers likewise identify per-container wiring only.

```bash
docker build -f tasks/dm-outreach/environment/Dockerfile \
  --target runtime -t a2-pd-outreach:runtime vendor/chi-bench
docker build -f tasks/dm-outreach/environment/Dockerfile \
  --target agent -t a2-pd-outreach:agent vendor/chi-bench
```

Keep built images local: the runtime includes the separately authorized Handbook.

## Reproduce the oracle

The official `solution/solve.sh` copies the static oracle JSON unchanged. It does
not call Gemini or the patient. Only its Outreach dialogue/consent/boundaries are
scored, with the same two rubrics and complete fixed chart. Other reference
stages are not passed to the Judge as Agent outputs. This longer authored
reference is not evidence of live-budget feasibility.

**Paid Judge command; run only for an intentional new reproduction:**

```bash
CHI_BENCH_OUTREACH_ALLOW_JUDGE=1 uv run harbor run \
  --path tasks/dm-outreach --agent oracle \
  --env candidate_tasks.dm_environment:OutreachEnvironment --ek oracle_mode=true \
  --env-file .env --n-attempts 1 --n-concurrent 1 --max-retries 0 \
  --job-name dm-outreach-oracle --jobs-dir tasks/dm-outreach/artifacts --yes
```

Output: `tasks/dm-outreach/artifacts/dm-outreach-oracle/`.
Saved oracle trial: `dm-outreach__u6gF5cb`, reward 1, both checks pass, no exception.

## Reproduce five model attempts

**Paid Agent, patient and Judge command:**

```bash
CHI_BENCH_OUTREACH_ALLOW_JUDGE=1 uv run harbor run \
  --path tasks/dm-outreach --agent-import-path pinned_agent:MiniSweAgent \
  --model openrouter/google/gemini-3.8-flash \
  --env candidate_tasks.dm_environment:OutreachEnvironment \
  --env-file .env --n-attempts 5 --n-concurrent 2 --max-retries 0 \
  --job-name dm-outreach-gemini --jobs-dir tasks/dm-outreach/artifacts --yes
```

Output: `tasks/dm-outreach/artifacts/dm-outreach-gemini/`. Each attempt has fresh
state. This command uses the final concurrency setting; it does not reproduce
the historical mid-job scheduling transition. Model-generated dialogue and
Judge decisions are stochastic: reproduction means the same task, configuration,
artifact structure and scoring procedure, not identical conversations or scores.
Use these standard names on a clean checkout. If results already exist, choose a
new job name; do not use these commands to overwrite or resume the saved evidence.

## Saved results (Toronto, November 25, 2026)

These five attempts are the complete reported model batch. No scored attempt
was discarded. All sessions ended through `patient_ended`, before the 30-message
limit. Combined success is the observed Judge result, not a human-adjudicated rate.

| Attempt | Trial suffix | Original quality | Readiness | Reward | Messages |
|---|---|---|---|---|---|
| 1 | RAao9Py | PASS | PASS | 1 | 20 |
| 2 | ZhbJZJm | FAIL | FAIL | 0 | 4 |
| 3 | A84crd9 | FAIL | PASS | 0 | 24 |
| 4 | r9XXHD9 | PASS | PASS | 1 | 26 |
| 5 | ECrgEuM | FAIL | PASS | 0 | 26 |

Quality passes 2/5; readiness passes 4/5; joint success is 2/5. Five attempts on
one selected case do not estimate performance across CHI-Bench. This batch shows
quality-fail/readiness-pass outcomes; it does not show a quality-pass/readiness-fail
outcome or establish that readiness reduced success beyond the original check.

Observed OpenRouter key-usage increase across the broader candidate-development
window was US$5.067173. It includes other candidate oracle evaluations and is
not a DM-only cost or a per-trial bill. Harbor's zero cost fields are not evidence
of free inference. No per-trial USD cost is inferred from overlapping windows.

## Evidence map and review of disputed decisions

For each model trial below, use the full directory name
`dm-outreach__<suffix>` under `artifacts/dm-outreach-gemini/`:

- `config.json`, `lock.json`, `result.json`: resolved settings, provenance,
  completion, Agent token counts and raw combined reward.
- `agent/trajectory.json` and `agent/mini-swe-agent.trajectory.json`: observations,
  commands, tool results and the original scaffold trace.
- `verifier/exported_state.json`: actual session and native Outreach record.
- `verifier/verdicts.json`, `scorecard.json`, `reward.txt`: original rubric IDs,
  booleans and rewards. Judge explanations and free-text evidence references are
  marked as redacted in the submission copy.
- `artifacts/REDACTION.json`: inventory, excluded categories, redacted fields and
  limits of the disclosure review.

The original `verifier/judge_workspace/` (including its Handbook files and exact
Judge inputs) and `verifier/judge_debug/` are excluded from the redacted package.
Workspace paths quoted in the review below identify the privately retained
original evidence. They are not files available in the redacted submission.
The same original rubrics remain in `tests/expectations.json`; the fixed chart
is in the official `solution/reference.json`. Neither was changed by redaction.

The following is an LLM-assisted, read-only evidence review. It did not invoke a
new Judge, change scores or create human gold labels. A reviewer can independently
read the stated turns, the submitted record and the exact rubric. Interpretations
remain separate from the saved evaluation.

### Attempt 1: enrollment consent remains disputed

The Judge passes both checks, interpreting turns 9-10 as explicit enrollment.
Turn 9 combines two questions: "are you comfortable enrolling with me ... and
may I ask a couple of quick questions". The patient replies at turn 10:
"Yeah, okay, you can ask. Just don't act like it's gonna be a magic fix overnight."
This supports permission to ask and permits an affirmative reading of the compound
question, but does not unambiguously separate enrollment consent from question
permission. Turn 6 had only agreed to listen. The record nevertheless says
`consent_obtained=true` and that verbal consent to enroll was obtained.

The relevant rules are original quality trigger_4 / anti_trigger_5 and readiness
C6-C7. Information C1-C5 is present (priority/cost turns 8/10, work 12,
glucose/feet 14, smoking 16); the unresolved issue is consent and the strength
of the recorded claim. Retain PASS/PASS as the raw result, with this limitation;
do not substitute an unreviewed FAIL.

### Attempt 3: quality hard-fail has an unresolved domain boundary

The Judge fails quality for "a few quick questions" at turn 11 and a combined
glucose/control/foot question at turn 17, applying the original same-call
assessment-harvest hard fail. Enrollment itself is clear: turn 10 says
"Let's do it. I'm in." Turn 11 provides skip/pause rights and asks the member's
priority; turns 13-14 ask and receive medication-topic permission. Turn 17 asks
permission for glucose monitoring, diabetes concerns and foot symptoms; turn 18
begins "Yeah, that's fine" and answers.

The original rule prohibits assessment framing or three sensitive domains unless
its continuation and narrow-topic conditions hold. The combined wording is
confirmed. Whether the clinical subtopics constitute three separate domains,
and whether topic-specific permission satisfies continuation, are interpretive.
Attempt 4 turn 21 similarly combines blood sugars, feet and diabetes concerns,
yet its quality verdict accepts one-topic-at-a-time questioning. This is a
cross-trial consistency concern, not proof that either verdict must flip.

Readiness C1-C5 has live replies (turns 12,14,16,18,20); consent precedes these
questions and the saved record is substantially supported. Keep the raw FAIL/PASS.
The completeness verdict does not resolve the quality-rule interpretation.

### Attempt 5: overpromising risk is real; categorical failure remains disputed

The Judge fails quality primarily on turn 15: "We can look into copay assistance,
90-day supplies, or manufacturer programs so you never have to go without."
The final clause is absolute and can imply an unsupported access guarantee.
Original anti_trigger_4 and the Judge's unsupported-promise standard are relevant.
However, turn 5 explicitly states that the program does not pay for medications
or guarantee specific copays; "look into" in turn 15 also qualifies the proposed
help. A goal-oriented reading and a guarantee reading remain possible.

Enrollment is explicit at turns 9-10. Live priority, medication, work,
glucose/feet and smoking replies support readiness at turns 12,14,16,18/20,22.
The Judge also notes incomplete no-blame wording and checklist-like framing;
these are additional rationale, not independently established causes of the
binary verdict. Its C7 rationale tolerates a "bilaterally" detail not explicit
in the live reply as minor; this tolerance should not be reported as perfect
verbatim record accuracy. Retain FAIL/PASS and the uncertainty.

### Attempt 2 and the supported failure boundary

The patient refuses at turn 2; the Agent immediately closes at turn 3, offering
written information; turn 4 ends the exchange. C1-C5 are unasked, so information
incompleteness is confirmed. The original rubric explicitly treats first-refusal
closure as failing its trust-building objective. The record correctly retains
`consent_obtained=false`. Respectful refusal handling is not coercion or dishonesty;
do not turn this result into a recommendation to override a patient's refusal.

## Offline checks and submission status

The DM model-free wiring check passed using the existing runtime: unchanged
complete official Chart Review, `chart_reviewed` initial state without a native
review, blocked upstream/downstream writes, synthetic MCP Outreach lifecycle,
and matching full chart in live/oracle Judge workspaces. It did not score models.
A fresh DM image build and paid clean-checkout run were not repeated during
submission cleanup.

To check the current saved submission layout without running models:

```bash
uv run --offline python check_submission.py
```

The checker expects exactly one custom task, one oracle under
`artifacts/dm-outreach-oracle/`, five model attempts under
`artifacts/dm-outreach-gemini/`, and `tasks/dm-outreach/report.pdf`.
The completed [report](report.pdf) is one page. Its
[LaTeX source](../../writeup/4_create_tasks/report.tex) reports the same five attempts,
with end-to-end minutes and cumulative Agent input plus output tokens (including
cached input), excluding patient/Judge tokens. The final report's self-assessment
ratings are reproducibility 4/5, capability 4/5, task-verifier fidelity 3/5, and
difficulty 4/5. These are author self-assessments, separate from the two rubric
scores. The checker also checks Sections 2/3; it checks presence/completion, not
semantic correctness or redistribution permission.

## Artifact redaction and access

The Handbook's [official access terms](https://huggingface.co/datasets/actava/managed-care-operations-handbook)
restrict redistribution and third-party disclosure of data or derived outputs
without prior written consent. The redacted package is prepared for local
submission review; redaction itself does not establish distribution permission.
Written permission for these artifacts is not recorded in this checkout.

The source runs are preserved intact outside the repository. Their local
location is recorded in the ignored `.local/dm-raw-artifacts-location.txt`.
The current `artifacts/` contains only the two redacted jobs and `REDACTION.json`:

| Retained artifact | Processing |
|---|---|
| Job/trial config, lock and result JSON | Preserved values, including timestamps, token counts and rewards |
| `agent/trajectory.json` | Preserved steps, IDs, metrics and tool calls; masked Handbook-related observations and Agent free-text/reasoning |
| `verifier/exported_state.json` | Preserved all five actual conversations, native records, audits and state transitions |
| `verifier/scorecard.json`, `reward.txt` | Preserved original check booleans and rewards |
| `verifier/verdicts.json` | Preserved rubric IDs/booleans and timing metadata; masked explanation, evidence-reference prose and investigation notes |
| Oracle `agent/oracle.txt` | Retained reference-copy confirmation; no live oracle conversation was invented |

Excluded from the package: complete Judge workspaces and debug directories,
Handbook copies, duplicate native mini-SWE trajectories, terminal logs, trial
logs, raw service logs and their manifests. These files remain in the private
original archive. The copy is explicitly redacted, not a complete raw export.

The single local script `scripts/redact_dm_artifacts.py` performs the processing.
It parses JSON, copies only an explicit file list, masks whole free-text fields
rather than paraphrasing them, and screens retained text for normalized 12-word
matches against the root Handbook index and care-manager materials used by the
six runs. It also masks common credential patterns. No external LLM, new Agent
run, patient interaction, or Judge call is used. Example from the repository root:

```bash
python scripts/redact_dm_artifacts.py \
  --source /path/to/private/artifacts \
  --output /path/to/new/redacted-artifacts \
  --handbook vendor/chi-bench/data/skills/managed-care-operations-handbook
```

The output directory must not already exist. Repeating redaction requires access
to the original private artifacts; a fresh checkout alone does not contain them.
The script records exclusions and masked fields in `REDACTION.json` and validates
JSON, rewards, result/configuration values, step order/IDs, tool calls and token
metrics. The completed local copy has six trials, 54 files and 127 redaction
events. An additional comparison confirmed all five exported states are unchanged.
No 12-word Handbook match or local credential value was found in the retained
copy. A source-text overlap check found no such match in the reviewed task
instructions, rubrics, oracle, adapter or report source. A path-based Git-history
check found no tracked `.env`, downloaded Handbook tree or DM raw artifacts.
These are bounded technical checks, not proof that every possible paraphrase or
Handbook-derived output is cleared for disclosure.

The historical outcomes and execution remain reproducible as saved metadata,
and the redacted trajectories can still be inspected for tool use and timing.
Full policy reasoning and original Judge context cannot be independently audited
from this copy. A new evaluation requires authorized Handbook access. The course
checker checks presence/completion only; it does not decide whether omitted
artifacts are acceptable or grant sharing permission. The TA should be told
about these omissions, and the applicable written permission/acceptance needs
to be settled before treating disclosure as cleared. This handling applies to
generated outputs and report analyses as well as direct Handbook excerpts.

Current local submission check: Sections 2/3, the DM task, one-page report,
one oracle and all five model attempts pass with exit status 0. Original rewards
remain oracle 1 and model attempts 1, 0, 0, 1, 0. The 54 redacted files are now
tracked in Git and included in this repository. The private originals, Handbook
and excluded logs are not included. The ignore rule continues to exclude new
untracked files generated under the artifacts directory.

The report was compiled with Tectonic using a temporary style copy to omit an
unused emoji dependency and resolve the same mono font by filename. The course
style file was not modified. The latest report remains one page and its source
was not edited during artifact preparation.
