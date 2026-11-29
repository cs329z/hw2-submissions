# CoreDNS v2 task: dnsmasq-to-CoreDNS migration

The agent moves a legacy dnsmasq resolver into the self-managed `corp-dns` CoreDNS
Helm release. The verifier runs the real dnsmasq and the real CoreDNS, one after the
other, and compares them on 1,860 question-level observations. Reward is 1 only when
every comparison is equal and the platform contract holds.

**Status: final campaign complete, 1 success in 5 attempts.** The oracle scores 1.
Four attempts failed on in-scope questions the agents did not test themselves; none
failed for an infrastructure or verifier reason. Two earlier development pilots both
passed. The one-page report is [`report.pdf`](report.pdf). Results and their
limitations are in [`dev/results.md`](dev/results.md), the arguments behind the
self-assessment ratings in [`dev/self-assessment-recommendations.md`](dev/self-assessment-recommendations.md).

This is a redesign of v1 (`coredns-upgrade-repair`, 5 of 5 successes). v1 is
preserved at commit `b045b6931caf6bed51bea488dde0e23b5264b9d6` and in
[`docs/task-design/v1-evidence/`](../../docs/task-design/v1-evidence/README.md).
Design decisions and limitations are in
[`docs/task-design/coredns-dnsmasq-migration.md`](../../docs/task-design/coredns-dnsmasq-migration.md).

## Layout

| Path | Purpose | In the agent's image |
| --- | --- | --- |
| `instruction.md`, `task.toml` | Problem statement and limits | Instruction is given to the agent |
| `environment/` | Dockerfile, tool lock, and `seed/` (legacy files, policy, docs, probe, starting overlay) | Yes |
| `tests/` | `verify.py`, `runtime.py`, `dnsdiff.py`, `cases.py`, trusted copies | No, arrives after the agent phase |
| `solution/` | Oracle overlay and `solve.sh` | No |
| `dev/` | Controls, freeze, summaries, ledger, coverage map | No |
| `artifacts/` | Harbor jobs and development evidence | No |

## The idea in plain words

- **dnsmasq** is a small DNS server. Here it answers some names itself and passes
  the rest to one of two bigger servers ("upstreams"): a *private* one for company
  names and a *default* one for everything else.
- **CoreDNS** is the DNS server used with Kubernetes. It is configured with a
  *Corefile*. A **Helm overlay** (`values.yaml`) is the input from which the chart
  generates that Corefile and the Kubernetes objects around it.
- The two servers think differently. dnsmasq has one-line directives with many
  built-in side effects. CoreDNS has a fixed chain of plugins. A line-by-line
  translation is usually subtly wrong.
- So the task is checked by **behavior**. For each question the verifier records the
  response code, the answer records, and which upstream received the question, from
  both servers, and requires them to be equal.

## Reproduce without any model call

Run from the repository root in a normal WSL or Linux shell with Docker and uv.

```bash
uv sync --locked
docker build --pull --no-cache -t coredns-dnsmasq-migration:dev \
  tasks/coredns-dnsmasq-migration/environment

# Answer-comparison rules on synthetic replies
docker run --rm -v "$PWD/tasks/coredns-dnsmasq-migration:/task:ro" \
  coredns-dnsmasq-migration:dev python /task/dev/comparator_selftest.py

# All controls, each in a fresh container, through the unchanged verifier
uv run --locked python tasks/coredns-dnsmasq-migration/dev/controls.py \
  --output /tmp/coredns-v2-controls-$(date +%s)

# Oracle through Harbor, written outside the submitted artifacts
uv run --locked harbor run --path tasks/coredns-dnsmasq-migration --agent oracle \
  --n-attempts 1 --n-concurrent 1 --job-name coredns-v2-review-oracle \
  --jobs-dir /tmp/coredns-v2-review-jobs --yes

# Frozen inputs unchanged
uv run --locked python tasks/coredns-dnsmasq-migration/dev/freeze.py check
```

Inspect `summary.json` of the control run for 45 matching expectations, and the
oracle trial's `verifier/reward.txt`, `verifier/checks.json` and
`verifier/runtime.json`. A finished command is not proof of reward 1.

The canonical commands are the ones in the course handout:

```bash
uv run harbor run --path tasks/coredns-dnsmasq-migration --agent oracle \
  --n-attempts 1 --n-concurrent 1 --job-name coredns-dnsmasq-migration-oracle \
  --jobs-dir tasks/coredns-dnsmasq-migration/artifacts --yes

uv run harbor run --path tasks/coredns-dnsmasq-migration \
  --agent-import-path pinned_agent:MiniSweAgent --model gemini/gemini-3.8-flash \
  --env-file .env --n-attempts 5 --n-concurrent 1 \
  --job-name coredns-dnsmasq-migration-gemini \
  --jobs-dir tasks/coredns-dnsmasq-migration/artifacts --yes
```

Native AMD64: `gh workflow run coredns-native-amd64.yml --ref v2-dnsmasq-migration`
builds from clean on an `ubuntu-24.04` x86-64 runner, runs every control and a
separate Harbor oracle, and uploads the evidence. It makes no model call.

## What the verifier writes

| File in `verifier/` | Content |
| --- | --- |
| `reward.txt` | `1` or `0` |
| `checks.json` | Status (`passed`, `candidate_failure`, `setup_failure`), stage, diagnostic, tool identities |
| `runtime.json` | Planned and completed comparisons, mismatches by class, every mismatch with both sides, sessions, auxiliary upstream questions |
| `observations.jsonl` | One record per comparison in question order |
| `sessions/*.log` | dnsmasq query log and CoreDNS log of every session |
| `candidate.yaml`, `rendered.yaml`, `Corefile` | The snapshot that was graded and what it rendered to |

`candidate_failure` means the submitted overlay is wrong. `setup_failure` means the
evaluator itself could not run, for example a tool identity mismatch or a legacy
reference that fails its anchors. Neither scores.

## Evidence index

| Evidence | Location |
| --- | --- |
| Requirement, case class and control map | [`dev/coverage.md`](dev/coverage.md) |
| Control descriptions | [`dev/controls.md`](dev/controls.md) |
| Control runs, native arm64 | `artifacts/development/controls/` |
| Repeated oracle, leak check, comparator self-test | `artifacts/development/qualification/` |
| Native AMD64 runs | `artifacts/development/qualification/native-amd64-run-*/` |
| Development oracles through Harbor | `artifacts/development/oracle-dev-1/`, `oracle-dev-2/` |
| Development pilots | `artifacts/development/pilot-1/`, `pilot-2/` |
| Canonical oracle | `artifacts/coredns-dnsmasq-migration-oracle/` |
| Canonical five attempts | `artifacts/coredns-dnsmasq-migration-gemini/` |
| Frozen inputs and the identity checks during the campaign | [`dev/frozen-inputs.json`](dev/frozen-inputs.json), [`dev/final-identity-checks.jsonl`](dev/final-identity-checks.jsonl) |
| Every model attempt, development and final | [`dev/attempt-ledger.json`](dev/attempt-ledger.json) |
| Final summary, audit and failure analysis | [`dev/final-summary.json`](dev/final-summary.json), [`dev/final-audit.json`](dev/final-audit.json), [`dev/final-failure-analysis.json`](dev/final-failure-analysis.json) |
| Results and analysis | [`dev/results.md`](dev/results.md) |
| Arguments behind the self-assessment ratings | [`dev/self-assessment-recommendations.md`](dev/self-assessment-recommendations.md) |
| Submission checker output | [`dev/submission-check.txt`](dev/submission-check.txt) |
