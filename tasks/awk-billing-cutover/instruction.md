# Nightly billing batch cutover

Harbor Valley Water bills its customers with a nightly batch in `/app/legacy`:
`run_nightly.sh` drives eight GNU Awk programs that have been in production since
2004. The batch is moving to a new platform image that has Python 3.12 and no awk.

Create **`/app/port/nightly.py`** so that

```bash
python3 /app/port/nightly.py <in_dir> <out_dir>
```

writes exactly the same set of files into `<out_dir>` as
`/app/legacy/run_nightly.sh <in_dir> <out_dir>`, each one byte-for-byte identical.

The cutover is accepted by a parallel run. Reproduce the legacy behaviour exactly,
including anything that looks like a defect. Fixes are scheduled for after cutover,
and the print vendor and Finance diff their feeds against the legacy output.

- `/app/legacy/DATA_DICTIONARY.md` describes the input files and the situations that
  occur in production. The acceptance nights are fresh nights drawn from that full
  range: anything described there can occur, and nothing outside it will.
- `/app/samples/2026-06-14/` holds one June night (`in/`) and the legacy output for it
  (`out/`). It does not show every situation in the dictionary, so matching it is not
  enough.
- gawk is installed here, so you can run the legacy batch on any input you construct.

Acceptance:

- There are 10 acceptance nights. Each one is run with `python3 /app/port/nightly.py
  <in_dir> <out_dir>`, where `<out_dir>` is an existing empty directory. The reward is
  1 only if, on every night, `nightly.py` exits with status 0 within 60 seconds and the
  set of files in `<out_dir>` and the bytes of every file are identical to the legacy
  batch's output.
- `nightly.py` runs on this image's Python 3.12 in isolated mode, with the standard
  library only (no site-packages; `PYTHON*` environment variables are ignored), as an
  unprivileged user that can write only to `<out_dir>`, its fresh empty working
  directory and `/tmp`.
- Neither awk nor `/app/legacy` exists at acceptance. `nightly.py` must not read
  anything under `/app/legacy`, and it runs as a single process with a single thread
  and a single interpreter: starting other processes, programs, threads or
  interpreters (subprocess, `os.system`, exec, fork, multiprocessing, threading,
  subinterpreters), loading native code (ctypes, or extension modules from outside
  the standard library) and walking the interpreter's object graph
  (`gc.get_objects`, `gc.get_referrers`, `gc.get_referents`) are blocked. It may
  import other Python modules that you put in `/app/port`. `/app/port` must contain
  no native code and be at most 5 MB in total.
