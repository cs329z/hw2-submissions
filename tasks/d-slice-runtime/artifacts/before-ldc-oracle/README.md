# D slice runtime pilot

This is an original evaluation of implementing a small embedded language runtime
from documentation. The language semantics are an explicitly scoped subset of D;
they are not claimed as an invented language. Initial assets are an empty Python
API, a CLI helper, six public programs, and an offline official language-reference
snapshot. No existing compiler implementation is supplied to the agent.

The reference interpreter in `solution/runtime.py` is separate from LDC. It obeys
the same pure-Python embedded API as the submitted implementation. All 53 original
test programs (365 input checks) were independently checked with official LDC
1.43.0 before the pilot; cached outcomes are in `tests/expected.json`. Reference
compiler validation logs are preserved under `artifacts/ldc-validation/`.

The complete Harbor oracle and empty-agent checks use the same verifier as the
model. Deliberately incorrect slice, cleanup, and constant-output implementations
are also tested by `tools/check_mutants.py`. A model pilot is one development run,
not the assignment's final five independent attempts or report.

The official documentation is attributed and licensed in `environment/docs/`.
`tools/fetch_docs.py` records source URLs and page hashes. Documentation covers
more of D than this task requires; `instruction.md` is the explicit scope boundary.

The pinned reference compiler release and archive hash are recorded at
`../../writeup/4_create_tasks/oracle_checks/ldc-1.43.0/release.json`. It is used only
during test development and is not required to build or run the submitted task.

## First pilot result

`artifacts/d-slice-runtime-pilot-01/` records one Mini-SWE-agent 2.4.6 attempt with
`openrouter/google/gemini-3.8-flash`: **52/53 programs passed, binary reward 0**.
There was no infrastructure exception. The agent voluntarily submitted after
89 tool actions, about 8m40s of agent execution (12m21s including setup and grading).
The largest recorded prompt contained 63,608 tokens.

The only failing program was `scalar_ref_parameter`. A normal variable was
accepted as a `ref` argument, but an array element such as `inc(a[1], x)` was
rejected with `TypeError: Ref argument must be a variable`. The preserved
`evaluator_impl.py`, lines 415-421, restricts binding to `VarLValue`, excluding
array-element lvalues. Official `function.txt`, under "Ref and Out Parameters",
requires lvalue arguments; the test also compiled and ran successfully with LDC.

All slices, strings, closures, cleanup, and interaction programs passed this
pilot. This is a narrow implementation omission, not evidence that the model
generally cannot implement this subset, and not evidence of context exhaustion.
`analysis.json` contains per-feature counts and failures. All 119 files in the
pre-run task snapshot were unchanged at evaluation completion.

Validation artifacts: oracle reward 1 (53/53); nop reward 0 (5/53, only error
cases); constant-output mutant 0/53; copied-slice mutant 42/53; ignored-cleanup
mutant 44/53. The final five-attempt submission run has not been launched.
