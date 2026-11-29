# Reimplement the legacy memscore scorer

The legacy memscore scorer turns recorded judge verdicts into memory-benchmark scores. Its
source code is lost, and it survives only as a scoring service that is being shut down. You
can query it with `memscore-legacy --data <dir> [--out <file>]`, which sends it a dataset and
writes the `results.json` it returns. `/app/memscore/README.md` describes the data format and
what the scorer computes in general terms. For everything the README leaves out, the legacy
scorer's behavior is the reference.

Write `/app/memscore/score.py`, a Python reimplementation that writes the same
`results.json` as `memscore-legacy` for any valid dataset in the documented format, not only
the sample in `/app/memscore/data`. It is run as `python score.py --data <dir> [--out <file>]`,
and writes `results.json` in the current directory by default.

- Your script is tested without the service: it must not run other programs, open network
  connections or load native code.
- Use only the Python standard library.

There is no test suite. Query the legacy scorer to find out how it behaves.
