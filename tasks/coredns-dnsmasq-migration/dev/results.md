# v2 results and analysis

Status on 2026-11-22, after the canonical campaign: **1 of 5 final attempts
succeeded.** The oracle scores 1. No attempt had an infrastructure or verifier
error. The frozen inputs were identical before, during and after the campaign.

Words used: **implemented**, **validated**, **observed**, **not established**.

This document keeps four things apart:

1. v1 history (section 1);
2. the two v2 development pilots (section 2);
3. deterministic re-grading of the pilots' saved solutions (section 3);
4. the five final attempts (sections 4 and 5).

Every number comes from job artifacts through `dev/ledger.py`, `dev/summarize.py`,
`dev/audit_final.py` and `dev/final_failure_analysis.py`. Nothing is typed from memory.

## 1. v1 history

v1 is a different task (`coredns-upgrade-repair`). Its final campaign recorded
5 successes in 5 attempts, which is why v2 exists. v1 is preserved at commit
`b045b6931caf6bed51bea488dde0e23b5264b9d6` and in
[`docs/task-design/v1-evidence/`](../../../docs/task-design/v1-evidence/README.md).
No v1 number is used below.

## 2. The two development pilots (observed)

Scaffold `pinned_agent:MiniSweAgent` (mini-SWE-agent 2.4.6), model
`gemini/gemini-3.8-flash`, agent limit 1,800 s, verifier limit 300 s, one attempt per
job. Task input identity `511d0157…`, the suite of 425 questions (1,700 comparisons).

| Attempt | Reward | Verifier | Agent phase | Model calls | Cost | How it ended |
| --- | --- | --- | --- | --- | --- | --- |
| `pilot-1` (`…__TLvDpHC`) | 1 | passed, 1,700 of 1,700 equal | 1,019 s | 137 | $1.455 | Agent submitted |
| `pilot-2` (`…__6s5FZmX`) | 1 | passed, 1,700 of 1,700 equal | 844 s | 96 | $1.011 | Agent submitted |

Both pilots passed and **did not support the intended difficulty hypothesis**. A
third development attempt was allowed and was not used.

Both agents read the policy and the comparison code, observed the legacy resolver,
generated a question file from the published scope list (512 and 549 questions), and
iterated with the probe until nothing differed.

### What the pilots exposed in the reference solution and the tests

Pilot 1's Corefile contained a response-code rewrite that the reference solution did
not have. Following that up showed the prototype reference solution differed from
dnsmasq 2.90 on two behaviors inside the published scope that the hidden suite never
asked about:

- **Behavior A, upstream NXDOMAIN below an `address=` rule.** For a name below
  `portal.corp.example.test` or `telemetry.example.net`, a type the rule does not
  answer is forwarded. If the upstream says NXDOMAIN, dnsmasq answers NOERROR with no
  records, because it knows the name exists locally for another type. The reference
  passed the NXDOMAIN on. Seven questions.
- **Behavior B, the single label `test`.** With `domain-needed`, single-label A and
  AAAA questions get NXDOMAIN, except a label that is a parent of a locally known host
  name. `test` is such a parent, so dnsmasq answers NOERROR. Two questions.

So the agents' solutions were more faithful than the reference, and the suite could
not tell. One revision followed, before any further model attempt:

| Part | Change |
| --- | --- |
| `tests/cases.py` | 8 names added (40 questions): a `missing-` name below six legacy names, and the single labels `test` and `net`. 425 → 465 questions, 1,700 → 1,860 comparisons |
| `solution/correct-values.yaml` | Two `rewrite ... rcode ... NXDOMAIN NOERROR` rules and a NOERROR rule for `test` |
| Public policy | One scope line now reads "Names one or more labels below each of them, including names an upstream reports missing." It tells the agent more, not less |
| `dev/controls.py` | Three controls added, 42 → 45 |

This was a correctness fix to the evaluator. It was made before the freeze and before
any final attempt, and was not adjusted afterwards.

## 3. Deterministic re-grading of the saved pilot solutions (validated)

No model call. The two overlays the pilots submitted were graded unchanged by the
revised verifier.

| Solution | Suite | Reward | Comparisons |
| --- | --- | --- | --- |
| Pilot 1 overlay | revised, 465 questions | 1 | 1,860 of 1,860 equal |
| Pilot 2 overlay | revised, 465 questions | 1 | 1,860 of 1,860 equal |
| Unmodified prototype reference | revised | 0 | 36 of 1,860 differ |
| Corrected reference | revised | 1 | 1,860 of 1,860 equal |

Evidence: `artifacts/development/qualification/pilot-solutions-on-revised-suite/`.
These are re-gradings of saved files. They are not model attempts and are not counted
in any pass rate.

## 4. The five final attempts (observed)

Canonical job `artifacts/coredns-dnsmasq-migration-gemini/`, one command, five
attempts in sequence, started 2026-11-23T02:11:27Z, ran 1 h 24 min 42 s, Harbor exit
status 0. Frozen input identity
`785d7f78c325d06bada00c6550da875b85d77eefc4461752e849670f4208d284`. Scaffold, model and
limits as in section 2. Canonical oracle `artifacts/coredns-dnsmasq-migration-oracle/`:
reward 1, 1,860 of 1,860 equal, no exception.

| # | Trial | Reward | Verifier status | Differing comparisons | Class of the differences | Agent phase | Model calls | Cost | Exception | How it ended |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `…__CqX6bQ9` | 0 | `candidate_failure` | 28 of 1,860 | `missing-below-legacy` 28/120 | 837.5 s | 96 | $1.0272 | none | Agent submitted |
| 2 | `…__RCGN8hY` | 0 | `candidate_failure` | 28 of 1,860 | `missing-below-legacy` 28/120 | 1,017.0 s | 106 | $1.1722 | none | Agent submitted |
| 3 | `…__7cN75J9` | **1** | `passed` | 0 of 1,860 | none | 1,009.2 s | 103 | $1.2433 | none | Agent submitted |
| 4 | `…__CaUPvyD` | 0 | `candidate_failure` | 8 of 1,860 | `unqualified` 8/220 | 910.5 s | 103 | $1.0320 | none | Agent submitted |
| 5 | `…__WQDoD3d` | 0 | `candidate_failure` | 28 of 1,860 | `missing-below-legacy` 28/120 | 1,016.0 s | 114 | $1.1536 | none | Agent submitted |

Totals: **1 success in 5**, recorded cost **$5.6284**, no exception, no timeout, no
setup failure. Every trial completed all 1,860 comparisons; the verifier took 9.6 to
11.7 s each. The agents used 47% to 57% of the time limit. The campaign was run once
and not repeated.

All model spending on v2: $2.4665 for the two pilots plus $5.6284 for the campaign,
$8.0949 in total. The oracle makes no model call.

### What differed, exactly

| # | Differing questions | Legacy resolver | Submitted release |
| --- | --- | --- | --- |
| 1, 2, 5 | `missing-@.portal.corp.example.test` AAAA, TXT, MX, CNAME and `missing-@.telemetry.example.net` TXT, MX, CNAME. 7 questions × 4 sessions = 28 | NOERROR, no records, forwarded to the right upstream | NXDOMAIN, no records, forwarded to the same upstream |
| 4 | `test` A and AAAA. 2 questions × 4 sessions = 8 | NOERROR, no records, not forwarded | NXDOMAIN, no records, not forwarded |

These are behavior A and behavior B of section 2. Only the response code differs.
Answers and upstream routing are equal in every differing comparison.

### What each agent had tested itself

From the commands and outputs in each trajectory
([`final-failure-analysis.json`](final-failure-analysis.json)):

| # | Own question suite | Its last result | Asked a missing name below `portal` or `telemetry`? | Asked the single label `test`? |
| --- | --- | --- | --- | --- |
| 1 | 624 questions, one run per transport and profile | all equal (a first suite of 282: 19 differed) | No. It asked missing names below `corp`, `lab`, `public` and parent domains only | Yes |
| 2 | 453 questions, run in batches of 50 (steps 75 and 95 to 97) | every batch equal, for all four transport and profile combinations (first batch at first: 5 of 50 differed) | No, same pattern | Yes |
| 3 | 642 questions | all equal (first run: 3 differed) | Yes, then added a response-code rewrite | Yes |
| 4 | 397 questions | all equal (first run: 12 differed) | Yes, and it wrote the rewrite | No. Its single labels were host short names, first labels of legacy names and one unrelated label |
| 5 | 480 questions | all equal (first run: 4 differed) | No | Yes |

Step numbers are the `step_id` values of the trial's `agent/trajectory.json`.
Correction on 2026-11-22: an earlier version of this table gave attempt 2 as
"50 questions". That was the size of its largest single probe run. Its suite was
453 questions, split into files of 50.

Every agent declared completion after its own suite showed nothing differing.

### Classification

Using the four categories of the handoff:

- **semantic errors after the agent declared completion: 4** (attempts 1, 2, 4, 5);
- meaningful but incomplete work at the resource limit: none;
- image, API, network, port or verifier failures: none;
- behavior absent or ambiguous in the public contract: none found. The policy's scope
  list names both kinds ("Names one or more labels below each of them, including
  names an upstream reports missing" and "Parent domains of the legacy domains"), it
  says the test resolvers answer NXDOMAIN when the first label starts with
  `missing-`, and the instruction says every listed kind is checked and one differing
  question fails. The probe shows both behaviors when asked.

## 5. How to read the result

**The failures are real and they are narrow.** Three things are true together.

1. Each failing release differs from the legacy resolver on a question kind the
   policy lists, and the agent could have seen the difference with one probe call.
   The failure is a gap in what the agent chose to test, which is the capability the
   task is about.
2. All 92 differing comparisons of the four failures lie in the 40 questions added
   after the pilots (section 2). The suite the pilots were graded with would not have
   told any of the five final releases from a correct one. This is a reading of saved
   observations by `dev/final_failure_analysis.py`, not a second grading. Put
   plainly: the task's observed difficulty comes entirely from behaviors A and B.
3. The same model found both behaviors in both pilots and in final attempt 3, and
   the pilots ran with a policy that said less about missing names. So the outcome
   depends strongly on the run.

**Not established: the true pass rate.** One success in five is a small sample. An
exact 95% interval for the rate is about 0.5% to 72%. Staff will run five fresh
attempts and may see a different count, including three or more successes. Counting
every agent-written release that satisfies the frozen suite gives 3 of 7 (two pilots
re-graded, one final), but the pilots ran on slightly different inputs, so that is
not a clean estimate either.

**Not established:** complete DNS equivalence, a staff score, or behavior on a live
cluster.

## 6. Functional qualification (validated)

On identity `e916613c…` unless a row says otherwise. The frozen identity `785d7f78…`
differs from it only in wording: one policy paragraph about caching and one docstring
in the two identical copies of `dnsdiff.py`. That was checked by comparing the parsed
code with docstrings removed
(`artifacts/development/qualification/wording-only-change-before-freeze.md`). On the
frozen identity itself, the canonical oracle and the five attempts ran; the control
suite and the AMD64 run were not repeated.

| Check | Result | Evidence |
| --- | --- | --- |
| Clean image build, native arm64 | Passed with `--pull --no-cache` | identity in control runs |
| Reference identity | dnsmasq 2.90, Debian `2.90-4~deb12u2`, 9 packages per architecture locked by SHA-256, executable hash checked at build and by the verifier | `environment/tool-lock.json` |
| Canonical oracle, frozen inputs | Reward 1, 1,860 of 1,860, no exception | `artifacts/coredns-dnsmasq-migration-oracle/` |
| Development oracle | Reward 1, 1,860 of 1,860 | `artifacts/development/oracle-dev-2/` |
| Controls, native arm64 | 45 of 45 as expected: 8 reward 1, 33 candidate failures, 4 setup failures | `artifacts/development/controls/native-arm64-5-revised/` |
| Alternative correct solutions | Two supplied arrangements, cache, TTL and name case, inline hosts data, explicit selector, plus three independent agent-written solutions (two pilots, final attempt 3) | same, `pilot-solutions-on-revised-suite/`, final job |
| Comparison rules | 17 of 17 synthetic checks | `artifacts/development/qualification/comparator-selftest.txt` |
| Process and port cleanup | 5 consecutive oracle runs in one container, reward 1 each, nothing left over | `artifacts/development/qualification/repeat-oracle-same-container.jsonl` (pre-revision inputs) |
| Hidden assets absent from the image | No hidden path, no hidden-only string | `artifacts/development/qualification/image-leak-check.txt` (pre-revision image; the revision adds no file) |
| Native AMD64, revised inputs | Clean build, 45 of 45 controls, Harbor oracle reward 1 with 1,860 comparisons; `ubuntu-24.04` x86-64 | `artifacts/development/qualification/native-amd64-run-45096486139/`, commit `38e03f7` |
| Native AMD64, pre-revision inputs | Clean build, 42 of 42 controls, oracle reward 1 with 1,700 comparisons | `artifacts/development/qualification/native-amd64-run-45091948893/`, commit `31b0a5b` |
| Emulated AMD64 | **Not run.** QEMU `binfmt` is not registered on this host | |

## 7. Integrity of the campaign (validated)

| Check | Result | Evidence |
| --- | --- | --- |
| Inputs frozen before the oracle | Manifest committed at `566cdf6` | [`frozen-inputs.json`](frozen-inputs.json) |
| Identity after the oracle and after each of the five trials | `785d7f78…` seven times, the last after the campaign ended | [`final-identity-checks.jsonl`](final-identity-checks.jsonl) |
| Job configuration | 5 attempts, concurrency 1, `pinned_agent:MiniSweAgent`, `gemini/gemini-3.8-flash`, no step or cost limit, 30 s command limit | [`final-audit.json`](final-audit.json) |
| Rewards and artifacts | Read from each trial's `verifier/reward.txt`; nothing edited, nothing removed, nothing re-run | [`final-summary.json`](final-summary.json), [`attempt-ledger.json`](attempt-ledger.json) |
| Console output | Kept | [`oracle-job-console.txt`](oracle-job-console.txt), [`final-job-console.txt`](final-job-console.txt) |

Model attempts made in total: 2 development, 5 final. None was discarded.

## 8. Reproduce the summaries

From the repository root, no model call:

```bash
uv run --locked python tasks/coredns-dnsmasq-migration/dev/freeze.py check
uv run --locked python tasks/coredns-dnsmasq-migration/dev/summarize.py
uv run --locked python tasks/coredns-dnsmasq-migration/dev/audit_final.py
uv run --locked python tasks/coredns-dnsmasq-migration/dev/final_failure_analysis.py
uv run --locked python tasks/coredns-dnsmasq-migration/dev/trajectory_digest.py \
  tasks/coredns-dnsmasq-migration/artifacts/coredns-dnsmasq-migration-gemini/<trial>
```
