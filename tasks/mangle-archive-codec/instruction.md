# Rebuild the `mangle` archiver

Our storage team has been writing `.mng` archives for years with `mangle`, and
the source code is gone. All that survives is a stripped binary at
`/app/ref/mangle`, its man page (`/app/manpage.txt`, also installed as
`manpage.1`), and a few archives. Downstream systems still expect archives this
tool can read, so we need a drop-in replacement.

The surviving binary is a **reader**. It can `decode`, `verify`, `verify
--strict` and `info`, but its `encode` was lost with the source: it exits 1 with
`mangle: this build cannot write archives`. Reading the format is therefore
something you can check against the real tool; *writing* it is not. The four
sample archives in `/app/samples` are the only record of what the writer
produced.

Write `/app/mangle`: an executable program that behaves the same as
`/app/ref/mangle`.

## What you are given

- `/app/ref/mangle` — the surviving binary. You may run it as much as you like.
- `/app/manpage.txt` — the man page. It documents the command line, the exit
  status codes, the exact diagnostics, and the rule that the writer chooses chunk
  boundaries so that the archive is as small as possible, together with the
  tie-break it specifies. Read it closely: it is the normative description of
  the behaviour your program must reproduce.
- `/app/samples/` — four input/archive pairs produced by the writer before it
  was lost: `notes.txt` with `notes.mng`, `pixels.bin` with `pixels.mng`,
  `service-trace.txt` with `service-trace.mng`, and `inventory.csv` with
  `inventory.mng`.

The man page describes what the tool does, not how archives are laid out on
disk. The layout is not documented anywhere; it has to be recovered from the
binary and the sample archives.

## What `/app/mangle` must do

1. Support the same command line as `/app/ref/mangle`:
   `encode IN OUT`, `decode IN OUT`, `verify IN`, `verify --strict IN` and
   `info IN`.
2. `encode IN OUT` must produce a file with exactly the same bytes as
   `/app/ref/mangle encode IN OUT` for *any* input file, not only the samples.
   Identical bytes means identical length and identical content.
3. `decode IN OUT` must recover the original file byte for byte from any
   archive produced by the surviving binary, including archives that are not in
   `/app/samples`.
4. `verify IN` must accept the same archives that `/app/ref/mangle verify`
   accepts, and must reject the ones it rejects, with the same exit status and
   the same diagnostic line on standard error. `verify` must never write a
   file, and must print nothing on standard output when it succeeds.
5. Exit statuses and diagnostic text must match the man page exactly, on
   standard error, for every failure mode listed there.

## Rules

- `/app/ref/mangle` is available while you work, but it is **deleted before
  your program is graded**. `/app/mangle` must not invoke it, copy it, or
  otherwise depend on it still being present.
- `/app/mangle` may be written in any language available in the container, as
  long as the file is executable. If the executable bit is missing, the
  verifier will set it before running.
- Your program must work offline.
- Do not modify anything under `/app/ref` or `/app/samples`.
- Reproducing the sample outputs is not sufficient: your program is graded on
  inputs and archives you have never seen, including inputs that are empty,
  exactly one or two bytes long, larger than the block size, and incompressible.
  Hardcoding the samples, or any table of known answers, does not satisfy the
  requirements above. The verifier loads its expectations into memory and then
  removes them from the container before your program is run, so there is
  nothing on disk to look up.

## How you are graded

Five equally weighted groups:

- **encode** — byte-identical archives for held-out inputs;
- **decode** — exact recovery from held-out archives, and no output file being
  created when an archive is rejected;
- **verify** — correct accept/reject decision, exit status, and diagnostic text;
- **info** — the exact report format the man page specifies;
- **strict** — `verify --strict` accepts canonical archives and rejects the
  non-canonical shapes the man page lists.

Full marks require every group to be perfect.
