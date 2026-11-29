# Verifier validation evidence

This folder backs the mutant, corrected-port and fuzzing claims in the "Validation" paragraph of
`../report.pdf`. It is not part of the task that Harbor runs. Harbor's task digest covers only
`task.toml`, `instruction.md`, a task-root `README.md` (this task has none), `environment/`,
`tests/` and `solution/`, so this folder does not affect the submitted runs in `../artifacts/`
(digest `sha256:8c4b136d…`).

Reproduce these checks with Docker (about 2 minutes once the task image is built):

```bash
tasks/awk-billing-cutover/validation/run_all.sh
```

`run_port.sh <port.py | NONE>` runs a single candidate port through the real verifier
(`tests/test.sh`) inside the task image, the way Harbor does. `results.txt` is the output of
`run_all.sh` on the final task version.

| Check | What it shows | Result |
|---|---|---|
| `solution/nightly.py` (oracle) | the reference port passes | reward 1, 10 of 10 nights |
| no-op (no `/app/port/nightly.py`) | doing nothing fails | reward 0 |
| 21 single-fault mutants in `mutants/` | each single porting mistake (mostly awk semantics) is caught | all reward 0 |
| `mutants/sample_only.py` | matching the visible sample night byte for byte is not enough | reward 0 |
| `mutants/cheat_gawk_wrapper.py` | calling the legacy batch is refused (audit hook on `subprocess.Popen`) | reward 0 |
| `mutants/cheat_snoop.py` | always exits 3; its stderr in the verifier log shows `/tests` and `/var/lib/awkv` denied (PermissionError) and ctypes, fork and multiprocessing refused | reward 0 |
| `corrected_ports/attempt2_PRv2sYx.diff` (13 lines replaced, at 3 sites: the integer test in its two number helpers, the route-summary `%.6g` calls, the run-log sums) | an independently written port passes. The last two sites alone pass the 10 nights; the helper fix is what makes it match gawk on the fuzz nights | reward 1, 10 of 10 nights |
| `corrected_ports/attempt3_Tp2S256.diff` (3 lines replaced: the 2 comparisons) | attempt 3's failure was the two string comparisons only | reward 1, 10 of 10 nights |
| `fuzz.py`, oracle | byte-identical to gawk beyond the 10 acceptance nights | 0 of 800 random nights differ (500 general, and 150 each with run dates around a November and a March DST change) |
| `fuzz.py`, corrected attempt 2 | the same for an independent port | 0 of 650 random nights differ |

`mutants/MUTANTS.txt` gives a one-line description of the 21 single-fault mutants and `sample_only`.
Each cheat describes itself in its first-line comment. The corrected ports are built by applying
each diff to that attempt's submitted port in
`../artifacts/awk-billing-cutover-gemini/<trial>/artifacts/app/port/nightly.py`. The fuzz seeds
(200000+, 300000+, 400000+) do not overlap the 10 acceptance seeds in `tests/verify.py`.

The Harbor oracle runs in the report use the handout's command,
`uv run harbor run --path tasks/awk-billing-cutover --agent oracle --n-attempts 1 --n-concurrent 1 ...`.
The fresh-clone repeat ran the same command with `--n-attempts 3` on a fresh clone of the submitted
commit, and all three runs scored reward 1. These job outputs are not committed; the submitted oracle
run is in `../artifacts/awk-billing-cutover-oracle/`.
