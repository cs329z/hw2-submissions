# Write regression tests for a merge request

You are reviewing a merge request (MR) to the marshmallow serialization library. The repository is at `/app`:

- `HEAD` is the MR as submitted.
- `HEAD~1` is the code before the MR (marshmallow 4.3.1).

The MR description:

> **Support list indexes in dotted attribute paths**
>
> Dotted `attribute` paths can now index into lists and tuples, e.g. `fields.String(attribute="items.0.name")` reads `obj["items"][0]["name"]`.
>
> While here:
> - move the attribute-access helpers (`get_value`, `set_value` and their private helpers) from `marshmallow.utils` into a new `marshmallow._access` module; `marshmallow.utils` still re-exports `get_value` and `set_value`;
> - tidy up the moved helpers, and make `is_collection` reuse `is_sequence_but_not_string`;
> - tidy up default handling in `Field.serialize` and `Field.deserialize`;
> - simplify `unknown=INCLUDE` handling in `Schema._deserialize`.
>
> No other behavior change is intended. Added tests; the full test suite passes.

The author intends exactly one behavior change: a dotted path segment made of digits indexes into a list or tuple. Everything else is meant to behave exactly as it did before the MR. However, the MR contains **more than one** unintended behavior change, and they are independent of each other.

"Behavior" means anything a caller can observe: return values, raised exceptions, and effects on the objects the library is given or returns.

## Your task

Write a pytest file at **`/app/tests/test_regression.py`** that catches **every** unintended behavior change in the MR:

1. For each unintended change, at least one test must **fail** when that change is present.
2. Every test must **pass** on a corrected version of the MR that keeps the new list-index feature but restores all other behavior to what it was before the MR.

## How your test file is graded

Your test file is copied out of `/app` and run with pytest against clean copies of the library code (your edits to `/app` are not used):

- **The corrected MR:** every test must pass. If any test fails here, the reward is 0.
- **For each unintended change on its own:** the corrected MR with only that one change put back. The change counts as caught if at least one test fails.

The reward is the fraction of the MR's unintended changes that your tests catch, from 0 to 1. A test that only checks the new list-index feature, or that expects the pre-MR behavior of the feature itself, catches nothing.

## Rules for the test file

- Test observable behavior through marshmallow's API (for example `marshmallow.Schema`, `marshmallow.fields`, `marshmallow.utils`). Import marshmallow normally.
- Do not inspect source code or bytecode. The file must not use `inspect`, `dis`, `__code__`, `__file__`, `open(`, `read_text` or `read_bytes`, must not run subprocesses, and must not reference `/app`.
- The file must be self-contained. It may use the Python standard library and pytest, but no other packages.
