# Self-assessment: recommended ratings, for the author's review

These were proposals for the author. The author reviewed them and wrote the
submitted report's self-assessment table personally; it carries the same four
ratings with the author's own reasons. The report is authoritative. This file only
records the arguments.

The rubric text quoted below is from `cs329z_assignment2_evaluation.pdf`, section 4.

| Axis | Recommended | Defensible range |
| --- | --- | --- |
| Reproducibility | 5 | 4 to 5 |
| Capability | 4 | 4 to 5 |
| Task–verifier fidelity | 4 | 4 to 5 |
| Difficulty | 3 | 3 to 4 |

## Reproducibility: 5

Rubric: "the environment builds, the oracle receives a reward of 1, and the oracle
artifact and all five model-attempt artifacts are present."

For:

- Canonical oracle on the frozen inputs: reward 1, 1,860 of 1,860 comparisons equal
  (`artifacts/coredns-dnsmasq-migration-oracle/`).
- All five model-attempt artifacts are present, and `check_submission.py` reports
  Section 4 complete (`dev/submission-check.txt`).
- Clean builds with `--pull --no-cache` on native arm64 and on a native x86-64 GitHub
  runner, each followed by all 45 controls and a Harbor oracle
  (`artifacts/development/qualification/native-amd64-run-45096486139/`).
- Every tool is pinned by version and SHA-256, including the nine Debian packages of
  dnsmasq per architecture, each with two download locations.
- Five oracle runs in a row in one container leave no process or busy port.

Against, and why it is still a 5:

- The x86-64 run and the 45 controls were made on identity `e916613c…`. The frozen
  identity `785d7f78…` differs only in wording (one policy paragraph and one
  docstring), checked by comparing the parsed code. On the frozen identity only the
  arm64 oracle and the five attempts ran.
- The image build downloads pinned packages. If both locations of a package were
  unreachable the build would fail. Not observed.
- Emulated AMD64 was not tried; native AMD64 was.

## Capability: 4

Rubric: "a specific capability that is useful in real world settings… not a trivial
strategy or a single command… meaningfully multi-turn."

For:

- Moving behavior from a legacy system to a different one, with the old system as
  the specification, is ordinary infrastructure work.
- Every attempt was long and iterative: 95 to 114 shell commands, 24 to 55 probe
  commands, and each agent's own suite (397 to 642 questions) at first still differed
  on 3 to 19 questions that it then fixed.
- No single command solves it. The starting overlay and several near misses score 0
  in the controls.

Against:

- The setting is a local simulation: no cluster, no rollout.
- The published scope list and the probe give strong guidance. What remains hard is
  thoroughness, which is a real but narrower skill than "migration" suggests.

A 5 is defensible if you weigh the realism of the scenario more than the amount of
guidance.

## Task–verifier fidelity: 4

Rubric: every checked behavior is stated or clearly implied; incorrect and incomplete
solutions are penalized; the starting state scores 0; correct solutions that differ
from the oracle are accepted; the check is more than file existence.

For:

- The verifier compares observed behavior of the real dnsmasq and the real CoreDNS.
  No expected answer is written by hand.
- 45 of 45 controls: 8 different correct solutions accepted, 33 wrong or incomplete
  ones rejected (including the unchanged starting overlay and an empty one), 4 broken
  evaluator states reported as setup faults instead of model failures.
- Three independent agent-written solutions, each structured differently from the
  oracle, score 1 (two pilots re-graded, final attempt 3).
- Every question kind that caused a final failure is named in the public scope list,
  and the instruction says each listed kind is checked and one difference fails.

Against, and why not a 5:

- The reference solution was wrong on two in-scope behaviors until the pilots'
  solutions exposed it, and the suite did not ask those questions. It was fixed
  before the freeze, but it shows the suite is a sample of the scope. Other
  unsampled differences may exist. A wider scratch sweep of 1,531 questions found
  none.
- Equality is claimed only for the published question kinds, not for all DNS
  behavior.

A 5 is defensible on the rubric's five bullets taken literally, since all five hold
for the frozen task.

## Difficulty: 3

Rubric: "5 points: The agent must succeed on the task in at most two of your five
attempts. 15 points: The agent's failures reflect a genuine shortcoming in the
capability your task targets. The task should not be hard because of ambiguity,
hidden assumptions, or contrived constraints." Staff runs decide the empirical part.

For:

- 1 success in 5 attempts, so the first criterion is met in the author's runs.
- No failure was caused by infrastructure, time, or the verifier. All four agents
  submitted on their own after their own tests showed no difference.
- Each failure is an untested question kind that the policy lists and the probe
  reveals: three agents never asked about a missing name below an `address=` domain,
  one never asked the single label `test`
  ([`final-failure-analysis.json`](final-failure-analysis.json)).

Against:

- The failures are narrow. All 92 differing comparisons lie in the 40 questions
  added after the pilots. With the suite the pilots were graded on, all five final
  attempts would have been accepted. The whole observed difficulty is two dnsmasq
  behaviors, nine questions of 465.
- A reviewer may see those two behaviors as corner cases of dnsmasq more than as
  a migration skill. The counter-argument is that the policy lists both kinds and
  that three agent runs of seven found them unaided.
- The outcome varies by run. Both pilots passed, with a policy that said less. Staff
  will run five fresh attempts. Three or more successes there is a real possibility.
  For scale only: if the true rate were 3 in 7, at most two successes in five would
  happen about 63% of the time.

A 4 is defensible if you count the observed 1 of 5 at face value. A 2 would
understate it: the criterion was met and the failures are not defects of the task.

## What I would not claim

- That the true pass rate is 20%.
- That the task is hard for the reason the design intended. The design bet was that
  choosing what to test would be hard throughout. In practice the agents covered
  almost everything and missed one of two specific behaviors.
- Complete DNS equivalence, or anything about a live cluster.
