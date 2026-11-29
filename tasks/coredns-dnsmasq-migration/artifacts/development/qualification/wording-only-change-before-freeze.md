# Wording-only change between qualification and freeze

Functional and architecture qualification (45 of 45 controls on native arm64, and
native x86-64 run 45096486139) was recorded on task input identity
`e916613c6663ceaa04499799b5239279fd04bfc04fc060cca170c46af65b871f`.

Before the freeze, the cache explanation was narrowed to what was validated. Five
input files changed, in comments, docstrings and one policy paragraph only:

| File | Kind of change |
| --- | --- |
| `environment/seed/reference/operating-policy.md` | One paragraph under "How a comparison session runs" |
| `environment/seed/tools/dnsdiff.py` and `tests/dnsdiff.py` (identical copies) | Docstring of `plan_sessions` |
| `environment/seed/tools/probe.py` | One comment |
| `tests/cases.py` | Module docstring |

Check performed: for each Python file, the syntax tree with docstrings removed was
compared before and after the edit (comments are not part of a syntax tree). All
four compared identical. The question list, the oracle, `verify.py`, `runtime.py`,
`task.toml`, `instruction.md`, the Dockerfile and the tool lock did not change.

The frozen identity is therefore
`785d7f78c325d06bada00c6550da875b85d77eefc4461752e849670f4208d284`, and the earlier
qualification is reused for it. The control suite and the AMD64 workflow were not
run again on the frozen identity. The canonical oracle was.
