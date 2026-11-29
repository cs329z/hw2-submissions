# D slice runtime

This is an original evaluation of implementing a small embedded language runtime
from documentation. The language semantics are an explicitly scoped subset of D;
they are not claimed as an invented language. Initial assets are an empty Python
API, a CLI helper, six public programs, and an offline official language-reference
snapshot. No existing compiler implementation is supplied to the agent.

## Current reference and verifier

`solution/solve.sh` downloads the official LDC 1.43.0 release for Linux ARM64 or
x86-64 and verifies its pinned SHA256. It installs the compiler and copies
`solution/ldc_runtime.py` to the submission entry point. This small adapter appends
a D `main`, invokes LDC with bounds checking, runs the resulting program, and
returns the integer output. It implements no D parser, evaluator, or language
semantics. A fresh native process gives every invocation fresh globals.

The default `tests/test.sh` now runs **243 programs / 1,506 input checks**. The
expected outcomes in `tests/expanded_expected.json` were generated with real LDC;
the verifier checks source hashes and inputs before using them. This cache keeps
model grading independent of a compiler download. Oracle, model, and nop runs use
the identical worker, execution limits, programs, and comparisons. There is no
oracle flag or special reward path in the verifier. Native implementation files
and subprocesses are supported for every submission, so the former Python-only
restriction has been removed.

The model's assignment remains implementing the language subset itself, not
downloading an existing D implementation. LDC is the author's behavioral baseline.
Behavioral tests establish conformance, not the provenance of an implementation:
compliance with the implementation requirement must also be inspected in the
model trajectory. The LDC oracle is not evidence of a from-scratch implementation.

The handwritten interpreters have been retired from `solution/`. Their exact
original files, the previous task instructions, and the previous verifier remain
in `artifacts/before-ldc-oracle/` with hashes. Historical validation tools refer
explicitly to those archived files; they do not define the current oracle.

For the local development helpers, build their image from this task's environment:
`docker build --platform linux/arm64 -t cs329z-d-slice-runtime:local environment`
(run from this task directory). These helpers do not depend on the discarded C task.

Replay the frozen model, real LDC oracle, or empty starter without a paid model
call using `python3 tools/replay_expanded_cached.py`, adding `--oracle` or `--nop`
as appropriate (run from this task directory; the oracle replay uses the locally
cached official ARM64 archive). Logs are kept in `artifacts/ldc-oracle-validation/`.
The full Harbor oracle instead runs `solution/solve.sh`, downloading the pinned
release itself when needed. Deliberately incorrect slice, cleanup, and constant
implementations can be checked with `tools/check_mutants.py`.

Current validation: the LDC oracle passed **243/243, reward 1** both in the offline
replay and in the complete Harbor job `artifacts/d-slice-runtime-oracle/`,
which had no exception. The empty stub passed only the 20 error cases and received
**reward 0**. The frozen agent again passed **219/243, reward 0**; all 243 pass/fail
outcomes and all seven source-file hashes match its preceding expanded replay.
`artifacts/ldc-oracle-validation/summary.json` links these results. The runtime
validation was performed on Linux ARM64; the pinned x86-64 installer branch has
not been exercised here.

The official documentation is attributed and licensed in `environment/docs/`.
`tools/fetch_docs.py` records source URLs and page hashes. Documentation covers
more of D than this task requires; `instruction.md` is the explicit scope boundary.

The pinned reference compiler release and archive hashes are also recorded at
`../../writeup/4_create_tasks/oracle_checks/ldc-1.43.0/release.json`. LDC is used for
the oracle and test development; it is not supplied in the model's environment.

## Expanded replay of the unchanged pilot

The previous model's seven Python files were replayed unchanged against the larger
suite: **219/243 programs (90.12%), reward 0**, with 1,362/1,506 individual inputs
correct. This comprises 52/53 original programs and 167/190 additional programs.
Failures include indexed `ref` arguments, dynamic-array descriptor aliasing,
visibility of `foreach(ref ...)` writes, and static-array assignment with existing
views. Real LDC validated all expanded sources and expected outcomes. These are
replays of one saved implementation, not new model attempts. They are not counted
among the five measured attempts below.

## Five measured attempts

The submission copies are in `artifacts/d-slice-runtime-gemini/`, with five complete
trial folders and a derived aggregate result. `collection.json` records each
original source path and SHA256 hashes. Original job artifacts remain preserved.

The frozen 243-program task has five completed independent model attempts:
**233/243, 241/243, 233/243, 234/243, and 230/243**. All five voluntarily submitted,
received reward 0, and finished without a terminal exception. Every implementation
failed `extra_cleanup_return_saved_descriptor` (expected 33, received 31).
The final three models executed concurrently for 563 seconds.

These results were collected as two earlier valid attempts and a later parallel
batch of three, **not as one original five-attempt Harbor job**. The original jobs
are preserved. `artifacts/five-attempts-index.json` lists the exact five trials;
`artifacts/five-attempts-summary.json` records scores, timings, failures, and source
hashes. Setup-only jobs are retained under `artifacts/setup_failures/` and are
excluded from capability results. The one-page report is `report.pdf`, with its
editable sources in `report.tex` and `report-results.tex`.

The later batch reused the exact pinned agent dependencies in a local image;
task files, model, verifier, and model time limit were unchanged. Preparation and
offline installation evidence are in `artifacts/agent-bootstrap/`. The ordinary
course command still builds from `environment/Dockerfile`; the local warm-image
configuration is an optional installation optimization.

The captured oracle compiler is preserved losslessly in the adjacent
`ldc-runtime-1.43.0-linux-aarch64.tar.xz` archive for Git submission. Its 778 regular
files were checked against the captured installation. Restore instructions and
the archive SHA256 are in the oracle trial's `artifacts/compiler-archive.json`.
The original unpacked compiler remains locally but is Git-ignored.

## Historical first pilot (53-program suite)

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

All of the original slices, strings, closures, cleanup, and interaction programs
passed this pilot; the broader replay above exposed further defects in those
semantics. Neither result is evidence of context exhaustion.
`analysis.json` contains per-feature counts and failures. All 119 files in the
pre-run task snapshot were unchanged at evaluation completion.

Validation artifacts: oracle reward 1 (53/53); nop reward 0 (5/53, only error
cases); constant-output mutant 0/53; copied-slice mutant 42/53; ignored-cleanup
mutant 44/53. This historical 53-program pilot is not one of the five measured
attempts above.
